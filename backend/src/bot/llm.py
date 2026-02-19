"""Ollama LLM client with streaming and sentence splitting."""

import logging
import re
from collections.abc import AsyncGenerator

from ollama import AsyncClient

from . import config

logger = logging.getLogger(__name__)

# Matches sentence-ending punctuation followed by whitespace or end of string
SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+")


class LLMClient:
    """Streams responses from Ollama and yields complete sentences."""

    def __init__(self) -> None:
        self._client = AsyncClient(host=config.OLLAMA_HOST)
        self._model = config.DEFAULT_OLLAMA_MODEL
        self._history: list[dict[str, str]] = []

    @property
    def model(self) -> str:
        return self._model

    @model.setter
    def model(self, value: str) -> None:
        self._model = value
        logger.info("LLM model set to: %s", value)

    def clear_history(self) -> None:
        self._history.clear()

    async def stream_sentences(self, user_text: str) -> AsyncGenerator[str, None]:
        """Stream LLM response, yielding complete sentences as they form.

        Also yields any remaining text when the stream ends (even if not
        terminated by sentence-ending punctuation).
        """
        self._history.append({"role": "user", "content": user_text})

        messages = [
            {"role": "system", "content": config.SYSTEM_PROMPT},
            *self._history,
        ]

        buffer = ""
        full_response = ""

        stream = await self._client.chat(
            model=self._model,
            messages=messages,
            stream=True,
        )

        async for chunk in stream:
            token = chunk["message"]["content"]
            buffer += token
            full_response += token

            # Try to split on sentence boundaries
            parts = SENTENCE_BOUNDARY.split(buffer)
            if len(parts) > 1:
                # Yield all complete sentences, keep the last (incomplete) part
                for sentence in parts[:-1]:
                    sentence = sentence.strip()
                    if sentence:
                        logger.debug("Sentence: %s", sentence)
                        yield sentence
                buffer = parts[-1]

        # Yield any remaining text
        remaining = buffer.strip()
        if remaining:
            yield remaining

        self._history.append({"role": "assistant", "content": full_response})
        logger.info("Full LLM response: %s", full_response)
