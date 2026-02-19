"""Silero VAD with state machine for speech segment detection."""

import logging
from enum import Enum

import numpy as np
import torch

from . import config

logger = logging.getLogger(__name__)


class VadState(Enum):
    IDLE = "idle"
    SPEAKING = "speaking"


class VoiceActivityDetector:
    """Detects speech segments using Silero VAD."""

    def __init__(self) -> None:
        self._model: torch.jit.ScriptModule | None = None
        self._state = VadState.IDLE
        self._speech_chunks: list[np.ndarray] = []
        self._silence_samples = 0
        self._silence_threshold_samples = int(
            config.INPUT_SAMPLE_RATE * config.SILENCE_THRESHOLD_MS / 1000
        )

    def load(self) -> None:
        model, _ = torch.hub.load(
            repo_or_dir="snakers4/silero-vad",
            model="silero_vad",
            trust_repo=True,
        )
        self._model = model
        logger.info("Silero VAD loaded")

    def reset(self) -> None:
        self._state = VadState.IDLE
        self._speech_chunks = []
        self._silence_samples = 0
        if self._model is not None:
            self._model.reset_states()

    def process(self, chunk: np.ndarray) -> np.ndarray | None:
        """Process an audio chunk. Returns a complete speech segment when detected, else None.

        Args:
            chunk: int16 audio at INPUT_SAMPLE_RATE

        Returns:
            Concatenated speech segment as int16 numpy array, or None
        """
        assert self._model is not None

        # Convert int16 to float32 for VAD
        audio_float = chunk.astype(np.float32) / 32768.0
        tensor = torch.from_numpy(audio_float)

        confidence = self._model(tensor, config.INPUT_SAMPLE_RATE).item()
        is_speech = confidence > config.VAD_THRESHOLD

        if self._state == VadState.IDLE:
            if is_speech:
                self._state = VadState.SPEAKING
                self._speech_chunks = [chunk]
                self._silence_samples = 0
                logger.debug("Speech started (confidence=%.2f)", confidence)
        elif self._state == VadState.SPEAKING:
            self._speech_chunks.append(chunk)
            if is_speech:
                self._silence_samples = 0
            else:
                self._silence_samples += len(chunk)
                if self._silence_samples >= self._silence_threshold_samples:
                    # End of speech detected
                    segment = np.concatenate(self._speech_chunks)
                    self._state = VadState.IDLE
                    self._speech_chunks = []
                    self._silence_samples = 0
                    self._model.reset_states()
                    logger.info(
                        "Speech segment: %.1f seconds",
                        len(segment) / config.INPUT_SAMPLE_RATE,
                    )
                    return segment

        return None

    @property
    def is_speaking(self) -> bool:
        return self._state == VadState.SPEAKING
