"""Speech-to-text using Hviske v2 (Whisper-based Danish model)."""

import asyncio
import logging

import numpy as np
import torch
from transformers import pipeline

from . import config

logger = logging.getLogger(__name__)


class SpeechToText:
    """Transcribes Danish speech using syvai/hviske-v2."""

    def __init__(self) -> None:
        self._pipe = None

    def load(self) -> None:
        self._pipe = pipeline(
            "automatic-speech-recognition",
            model=config.STT_MODEL,
            device=config.STT_DEVICE,
            torch_dtype=torch.float32,
        )
        logger.info("STT model loaded: %s (device=%s)", config.STT_MODEL, config.STT_DEVICE)

    async def transcribe(self, audio: np.ndarray) -> str:
        """Transcribe int16 audio at INPUT_SAMPLE_RATE. Runs in executor to avoid blocking."""
        assert self._pipe is not None

        # Convert int16 to float32 normalized
        audio_float = audio.astype(np.float32) / 32768.0

        loop = asyncio.get_running_loop()
        result = await loop.run_in_executor(
            None,
            lambda: self._pipe(
                {"raw": audio_float, "sampling_rate": config.INPUT_SAMPLE_RATE},
            ),
        )

        text = result["text"].strip()
        logger.info("Transcription: %s", text)
        return text
