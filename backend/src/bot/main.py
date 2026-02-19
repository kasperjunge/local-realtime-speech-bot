"""FastAPI server with WebSocket endpoint for the speech bot."""

import asyncio
import json
import logging

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse

from . import config
from .llm import LLMClient
from .pipeline import Pipeline
from .stt import SpeechToText
from .tts import TextToSpeech
from .vad import VoiceActivityDetector

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI()

# Global components
vad = VoiceActivityDetector()
stt = SpeechToText()
llm = LLMClient()
tts = TextToSpeech()
pipeline = Pipeline(vad=vad, stt=stt, llm=llm, tts=tts)

# Connected WebSocket clients
clients: set[WebSocket] = set()


async def broadcast(event: dict) -> None:
    """Send an event to all connected WebSocket clients."""
    message = json.dumps(event)
    disconnected = set()
    for ws in clients:
        try:
            await ws.send_text(message)
        except Exception:
            disconnected.add(ws)
    clients.difference_update(disconnected)


@app.on_event("startup")
async def startup() -> None:
    logger.info("Loading models...")
    loop = asyncio.get_running_loop()

    # Load models in executor (they are CPU/GPU bound)
    await loop.run_in_executor(None, vad.load)
    await loop.run_in_executor(None, stt.load)
    await loop.run_in_executor(None, tts.load)

    pipeline.set_broadcast(broadcast)
    logger.info("All models loaded")


@app.get("/health")
async def health() -> JSONResponse:
    return JSONResponse({"status": "ok"})


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    clients.add(ws)
    logger.info("WebSocket client connected (%d total)", len(clients))

    # Notify client that models are ready
    await ws.send_text(json.dumps({"type": "models_loaded"}))

    try:
        while True:
            raw = await ws.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                logger.warning("Invalid JSON from client: %s", raw)
                continue

            msg_type = msg.get("type")
            logger.info("Received message: %s", msg)

            if msg_type == "start":
                logger.info("Starting pipeline...")
                await pipeline.start()
                logger.info("Pipeline start() returned")

            elif msg_type == "stop":
                await pipeline.stop()

            elif msg_type == "interrupt":
                pipeline.interrupt()

            elif msg_type == "config":
                if "model" in msg:
                    llm.model = msg["model"]
                if "speaker" in msg:
                    try:
                        tts.speaker = msg["speaker"]
                    except ValueError as e:
                        await ws.send_text(json.dumps({"type": "error", "message": str(e)}))

            else:
                logger.warning("Unknown message type: %s", msg_type)

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    finally:
        clients.discard(ws)


def main() -> None:
    uvicorn.run(
        "bot.main:app",
        host=config.WS_HOST,
        port=config.WS_PORT,
        log_level="info",
    )


if __name__ == "__main__":
    main()
