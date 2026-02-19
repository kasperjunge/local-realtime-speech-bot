"""Pipeline orchestration: VAD → STT → LLM → TTS with interruption support."""

import asyncio
import logging
from enum import Enum
from typing import Any

from .audio import AudioInput, AudioOutput
from .llm import LLMClient
from .stt import SpeechToText
from .tts import TextToSpeech
from .vad import VoiceActivityDetector

logger = logging.getLogger(__name__)

# Seconds to ignore mic input after playback ends (prevents echo feedback)
POST_PLAYBACK_COOLDOWN = 0.8


class PipelineState(Enum):
    IDLE = "idle"
    LISTENING = "listening"
    PROCESSING = "processing"
    SPEAKING = "speaking"


class Pipeline:
    """Orchestrates the full voice conversation pipeline."""

    def __init__(
        self,
        vad: VoiceActivityDetector,
        stt: SpeechToText,
        llm: LLMClient,
        tts: TextToSpeech,
    ) -> None:
        self._vad = vad
        self._stt = stt
        self._llm = llm
        self._tts = tts
        self._audio_in = AudioInput()
        self._audio_out = AudioOutput()
        self._state = PipelineState.IDLE
        self._running = False
        self._task: asyncio.Task | None = None
        self._broadcast: Any = None  # Set by server to broadcast WebSocket events
        self._interrupted = False
        self._muted = False  # True while we should ignore mic input

    @property
    def state(self) -> PipelineState:
        return self._state

    def set_broadcast(self, broadcast_fn: Any) -> None:
        self._broadcast = broadcast_fn

    async def _emit(self, event: dict) -> None:
        if self._broadcast:
            await self._broadcast(event)

    async def _set_state(self, state: PipelineState) -> None:
        self._state = state
        state_name = "listening" if state == PipelineState.LISTENING else state.value
        await self._emit({"type": "state", "state": state_name})
        logger.info("Pipeline state: %s", state.value)

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._vad.reset()
        await self._audio_in.start()
        self._task = asyncio.create_task(self._run_loop())
        logger.info("Pipeline started")

    async def stop(self) -> None:
        self._running = False
        self._audio_out.interrupt()
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        await self._audio_in.stop()
        await self._set_state(PipelineState.IDLE)
        logger.info("Pipeline stopped")

    def interrupt(self) -> None:
        """Interrupt current playback/processing."""
        self._interrupted = True
        self._audio_out.interrupt()

    async def _drain_mic_queue(self) -> None:
        """Discard all queued mic chunks to prevent stale audio from triggering VAD."""
        while True:
            try:
                self._audio_in._queue.get_nowait()
            except (asyncio.QueueEmpty, AttributeError):
                break

    async def _run_loop(self) -> None:
        logger.info("_run_loop started")
        try:
            await self._set_state(PipelineState.LISTENING)

            while self._running:
                try:
                    chunk = await self._audio_in.read()
                except asyncio.CancelledError:
                    break

                # Skip mic input while muted (during/after playback)
                if self._muted:
                    continue

                if self._state == PipelineState.LISTENING:
                    segment = self._vad.process(chunk)
                    if segment is not None:
                        await self._handle_speech(segment)

        except Exception:
            logger.exception("_run_loop crashed")

    async def _handle_speech(self, audio_segment) -> None:
        """Process a detected speech segment through STT → LLM → TTS."""
        self._interrupted = False
        await self._set_state(PipelineState.PROCESSING)

        # STT
        text = await self._stt.transcribe(audio_segment)
        if not text or text.isspace():
            await self._set_state(PipelineState.LISTENING)
            return

        await self._emit({"type": "transcription", "text": text})

        # Mute mic during TTS playback to prevent echo feedback
        self._muted = True
        await self._set_state(PipelineState.SPEAKING)
        full_response = ""

        try:
            async for sentence in self._llm.stream_sentences(text):
                if self._interrupted:
                    logger.info("Pipeline interrupted during LLM streaming")
                    break

                full_response += (" " if full_response else "") + sentence
                await self._emit({"type": "response_chunk", "text": sentence})

                # Synthesize and play this sentence
                try:
                    audio = await self._tts.synthesize(sentence)
                except Exception:
                    logger.exception("TTS failed for sentence: %s", sentence)
                    continue

                if self._interrupted:
                    break

                completed = await self._audio_out.play(audio)
                if not completed:
                    # Playback was interrupted
                    break
        except Exception as e:
            logger.exception("LLM/TTS pipeline error")
            await self._emit({"type": "error", "message": str(e)})

        await self._emit({"type": "response_done", "full_text": full_response})

        # Cooldown: wait for echo to die, drain stale audio, reset VAD
        await asyncio.sleep(POST_PLAYBACK_COOLDOWN)
        self._vad.reset()
        await self._drain_mic_queue()
        self._muted = False

        await self._set_state(PipelineState.LISTENING)
