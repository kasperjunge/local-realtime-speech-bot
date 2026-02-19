"""Text-to-speech using Plapre Pico."""

import asyncio
import logging

import numpy as np
from plapre import Plapre

from . import config

logger = logging.getLogger(__name__)


class TextToSpeech:
    """Synthesizes Danish speech using Plapre Pico."""

    def __init__(self) -> None:
        self._model: Plapre | None = None
        self._speaker = config.DEFAULT_SPEAKER

    @property
    def speaker(self) -> str:
        return self._speaker

    @speaker.setter
    def speaker(self, value: str) -> None:
        if value not in config.VALID_SPEAKERS:
            raise ValueError(f"Invalid speaker: {value}. Must be one of {config.VALID_SPEAKERS}")
        self._speaker = value
        logger.info("TTS speaker set to: %s", value)

    def load(self) -> None:
        self._model = Plapre(config.TTS_MODEL)
        logger.info("TTS model loaded: %s", config.TTS_MODEL)

    async def synthesize(self, text: str) -> np.ndarray:
        """Synthesize text to audio. Returns float32 numpy array at OUTPUT_SAMPLE_RATE.

        Runs in executor to avoid blocking the event loop.
        """
        assert self._model is not None

        loop = asyncio.get_running_loop()
        model = self._model
        speaker_name = self._speaker

        def _synth():
            spk = model._resolve_speaker(speaker_name, None, None)
            result = model._generate_audio(text, spk, temperature=0.8, top_p=0.95, top_k=50, max_tokens=500)
            if result is None:
                return np.array([], dtype=np.float32)
            return result

        audio = await loop.run_in_executor(None, _synth)

        # Ensure float32 numpy array
        if not isinstance(audio, np.ndarray):
            audio = np.array(audio, dtype=np.float32)
        elif audio.dtype != np.float32:
            audio = audio.astype(np.float32)

        logger.debug("Synthesized %d samples for: %s", len(audio), text[:50])
        return audio
