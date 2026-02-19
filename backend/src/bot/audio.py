"""Audio capture and playback using sounddevice."""

import asyncio
import logging
import threading

import numpy as np
import sounddevice as sd

from . import config

logger = logging.getLogger(__name__)


class AudioInput:
    """Captures microphone audio into an asyncio queue."""

    def __init__(self) -> None:
        self._queue: asyncio.Queue[np.ndarray] | None = None
        self._stream: sd.InputStream | None = None
        self._loop: asyncio.AbstractEventLoop | None = None

    def _callback(
        self, indata: np.ndarray, frames: int, time_info: object, status: sd.CallbackFlags
    ) -> None:
        if status:
            logger.warning("Audio input status: %s", status)
        if self._queue is not None and self._loop is not None:
            data = indata[:, 0].copy()
            self._loop.call_soon_threadsafe(self._queue.put_nowait, data)

    async def start(self) -> "AudioInput":
        self._loop = asyncio.get_running_loop()
        self._queue = asyncio.Queue()
        chunk_samples = int(config.INPUT_SAMPLE_RATE * config.INPUT_CHUNK_DURATION_MS / 1000)
        self._stream = sd.InputStream(
            samplerate=config.INPUT_SAMPLE_RATE,
            channels=config.INPUT_CHANNELS,
            dtype=config.INPUT_DTYPE,
            blocksize=chunk_samples,
            callback=self._callback,
        )
        self._stream.start()
        logger.info("Microphone started (%d Hz, %d ms chunks)", config.INPUT_SAMPLE_RATE, config.INPUT_CHUNK_DURATION_MS)
        return self

    async def read(self) -> np.ndarray:
        assert self._queue is not None
        return await self._queue.get()

    async def stop(self) -> None:
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        self._queue = None
        logger.info("Microphone stopped")


class AudioOutput:
    """Plays audio using a continuous OutputStream with interruptible playback."""

    def __init__(self) -> None:
        self._interrupt = asyncio.Event()

    def interrupt(self) -> None:
        self._interrupt.set()

    async def play(self, audio: np.ndarray, sample_rate: int = config.OUTPUT_SAMPLE_RATE) -> bool:
        """Play audio continuously. Returns True if completed, False if interrupted."""
        self._interrupt.clear()

        if len(audio) == 0:
            return True

        loop = asyncio.get_running_loop()
        done_event = asyncio.Event()
        offset = 0
        interrupted = False

        def _callback(outdata: np.ndarray, frames: int, time_info: object, status: sd.CallbackFlags) -> None:
            nonlocal offset, interrupted
            if status:
                logger.warning("Audio output status: %s", status)

            remaining = len(audio) - offset
            if remaining <= 0 or interrupted:
                outdata[:] = 0
                raise sd.CallbackStop
            elif remaining < frames:
                outdata[:remaining] = audio[offset : offset + remaining].reshape(-1, 1)
                outdata[remaining:] = 0
                offset += remaining
                raise sd.CallbackStop
            else:
                outdata[:] = audio[offset : offset + frames].reshape(-1, 1)
                offset += frames

        stream = sd.OutputStream(
            samplerate=sample_rate,
            channels=1,
            dtype="float32",
            callback=_callback,
            finished_callback=lambda: loop.call_soon_threadsafe(done_event.set),
        )
        stream.start()

        # Wait for playback to finish OR interrupt
        try:
            while not done_event.is_set():
                # Check interrupt every 50ms
                try:
                    await asyncio.wait_for(done_event.wait(), timeout=0.05)
                except asyncio.TimeoutError:
                    pass

                if self._interrupt.is_set():
                    interrupted = True
                    logger.info("Playback interrupted")
                    stream.abort()
                    return False
        finally:
            stream.stop()
            stream.close()

        return True
