"""Extension contracts. No model, network, or background worker is started."""

from typing import Iterable, Protocol


class AnswerProvider(Protocol):
    def __call__(
        self, question: str, hits: list[dict], length: int
    ) -> tuple[str, list[dict]]: ...


class Retriever(Protocol):
    def rank(
        self, query: str, method: str, k: int, threshold: float, exact: bool
    ) -> list[dict]: ...


class Chunker(Protocol):
    def __call__(self, text: str, cfg) -> Iterable[tuple[int, int, str]]: ...


class Encoder(Protocol):
    def encode(self, texts: list[str]) -> list[list[float]]: ...


class VectorStore(Protocol):
    def search(
        self, vector: list[float], allowed_ids: list[int], k: int
    ) -> list[dict]: ...


class QueryTransform(Protocol):
    def __call__(self, query: str) -> str: ...


class Reranker(Protocol):
    def __call__(self, query: str, hits: list[dict]) -> list[dict]: ...


class Workflow(Protocol):
    def run(self, query: str, allowed_ids: list[int]) -> dict: ...


class TaskQueue(Protocol):
    def submit(self, task: str, payload: dict) -> str: ...


class AudioProvider(Protocol):
    def transcribe(self, audio: bytes) -> str: ...
    def speak(self, text: str) -> bytes: ...
