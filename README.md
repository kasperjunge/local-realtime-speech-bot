# Realtime Speech Bot

A local, real-time voice conversation app for Danish. Talk to an LLM through your microphone and hear it respond — all running on your own hardware with no cloud APIs.

The app listens for speech, transcribes it, generates a response with a local LLM, and speaks the answer back to you in real time. The entire pipeline streams sentence-by-sentence so responses feel natural and fast.

## How It Works

```
Microphone → VAD → Speech-to-Text → LLM → Text-to-Speech → Speaker
```

- **Voice Activity Detection** — Silero VAD detects when you start and stop speaking
- **Speech-to-Text** — [Hviske v2](https://huggingface.co/syvai/hviske-v2) (Whisper-based, optimized for Danish)
- **LLM** — Any model running on [Ollama](https://ollama.com) (default: `gemma3:270m`)
- **Text-to-Speech** — [Plapre](https://github.com/syv-ai/plapre) with 5 Danish voices
- **Interruptible** — Start speaking at any time to interrupt the bot mid-response

## Architecture

- **Python backend** (FastAPI + WebSocket) handles all audio capture, ML inference, and playback
- **Electron frontend** (React + Tailwind) provides the chat UI and connects over WebSocket
- **Ollama** runs as an external service for LLM inference

The Electron app spawns the Python backend automatically — just start the app and everything connects.

## Prerequisites

- **macOS** with Apple Silicon (M1/M2/M3/M4) — uses Metal Performance Shaders for ML acceleration
- **Python 3.12+**
- **Node.js 18+**
- **[uv](https://docs.astral.sh/uv/)** — Python package manager
- **[Ollama](https://ollama.com)** — local LLM runtime

## Setup

### 1. Install Ollama and pull a model

```bash
# Install Ollama (https://ollama.com)
brew install ollama

# Start the Ollama service
ollama serve

# Pull the default model (or any model you prefer)
ollama pull gemma3:270m
```

### 2. Plapre prerequisites

Accept Plapre model agreement, and create Hugging Face token as described in the [prerequisites](https://github.com/syv-ai/plapre?tab=readme-ov-file#prerequisites)

### 3. Install backend dependencies

```bash
cd backend
uv sync
```

This downloads and installs PyTorch, Whisper, Silero VAD, Plapre TTS, and all other Python dependencies. First run will also download the ML model weights from HuggingFace (~1-2 GB).

### 4. Install frontend dependencies

```bash
cd electron
npm install
```

## Running

### Development mode (recommended)

Start the Electron app, which automatically spawns the Python backend:

```bash
cd electron
npm run dev
```

The app will:
1. Start the Python backend on `localhost:8765`
2. Wait for all ML models to load
3. Open the UI window

### Running backend separately

If you prefer to run the backend on its own (useful for debugging):

```bash
cd backend
uv run python -m bot.main
```

Then start the Electron frontend in a separate terminal:

```bash
cd electron
npm run dev
```

## Usage

1. Click **Start** to begin listening
2. Speak in Danish — the bot detects when you stop talking
3. Your speech is transcribed and shown in the chat
4. The bot responds with synthesized Danish speech
5. Interrupt anytime by speaking while the bot is talking
6. Click **Stop** to pause, or close the app

### Settings

- **Ollama model** — type any model name installed in Ollama
- **Speaker** — choose from 5 Danish TTS voices: Tor, Ida, Liv, Ask, Kaj

## Project Structure

```
realtime-speech-bot/
├── backend/
│   ├── src/bot/
│   │   ├── main.py        # FastAPI server + WebSocket endpoint
│   │   ├── config.py       # All configuration constants
│   │   ├── pipeline.py     # VAD → STT → LLM → TTS orchestration
│   │   ├── audio.py        # Microphone input + speaker output
│   │   ├── vad.py          # Silero VAD speech detection
│   │   ├── stt.py          # Hviske v2 speech-to-text
│   │   ├── llm.py          # Ollama LLM client (streaming)
│   │   └── tts.py          # Plapre text-to-speech
│   └── pyproject.toml
└── electron/
    ├── src/
    │   ├── main/            # Electron main process (spawns backend)
    │   ├── preload/         # Security bridge
    │   └── renderer/        # React UI (chat, settings, status)
    └── package.json
```

## Configuration

All defaults live in `backend/src/bot/config.py`. Key settings:

| Setting | Default | Description |
|---------|---------|-------------|
| LLM model | `gemma3:270m` | Ollama model name (changeable in UI) |
| TTS speaker | `ida` | Danish voice (changeable in UI) |
| VAD silence threshold | 700ms | How long to wait before ending a speech segment |
| STT model | `syvai/hviske-v2` | Whisper-based Danish transcription |
| TTS model | `syvai/plapre-pico` | Danish speech synthesis |

## Troubleshooting

**"Connection refused" or backend won't start**
- Make sure Ollama is running: `ollama serve`
- Check that port 8765 is free: `lsof -i :8765`

**No audio input/output**
- Grant microphone permission to the terminal or Electron app in System Settings > Privacy & Security > Microphone

**Slow first response**
- ML models are loaded on first startup — subsequent responses are faster
- Ollama model loading also takes a moment on first use

**Want to use a different language?**
- Swap the STT model in `config.py` for a different Whisper variant
- Change the `SYSTEM_PROMPT` to your target language
- Replace the TTS model with one that supports your language

## License

MIT
