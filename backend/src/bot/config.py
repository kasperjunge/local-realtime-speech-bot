"""Constants and default configuration."""

# Audio input (microphone)
INPUT_SAMPLE_RATE = 16000
INPUT_CHANNELS = 1
INPUT_DTYPE = "int16"
INPUT_CHUNK_DURATION_MS = 32  # 32ms = 512 samples at 16kHz (Silero VAD minimum)

# Audio output (playback)
OUTPUT_SAMPLE_RATE = 24000
OUTPUT_CHANNELS = 1
OUTPUT_CHUNK_DURATION_MS = 100  # 100ms chunks for interruptible playback

# VAD
VAD_THRESHOLD = 0.5
SILENCE_THRESHOLD_MS = 700  # silence duration to mark end of speech

# STT
STT_MODEL = "syvai/hviske-v2"
STT_DEVICE = "mps"
STT_DTYPE = "float32"

# LLM
DEFAULT_OLLAMA_MODEL = "gemma3:270m"
OLLAMA_HOST = "http://localhost:11434"
SYSTEM_PROMPT = (
    "Du er en venlig og hjælpsom dansk samtalepartner. "
    "Svar kort og naturligt på dansk. "
    "Hold dine svar korte — maks 2-3 sætninger — medmindre brugeren beder om mere."
)

# TTS
TTS_MODEL = "syvai/plapre-pico"
DEFAULT_SPEAKER = "ida"
VALID_SPEAKERS = ["tor", "ida", "liv", "ask", "kaj"]

# Server
WS_HOST = "localhost"
WS_PORT = 8765
