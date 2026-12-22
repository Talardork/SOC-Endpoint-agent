import math
import re
from collections import Counter
from pathlib import Path

from app.schemas import RetrievedChunk


TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return TOKEN_PATTERN.findall(text.lower())


class LocalKnowledgeRetriever:
    def __init__(self, knowledge_dir: Path | None = None) -> None:
        root = Path(__file__).resolve().parent.parent
        self.knowledge_dir = knowledge_dir or root / "knowledge"
        self.chunks: list[dict[str, str]] = []
        self._document_frequency: Counter[str] = Counter()
        self._index: list[dict[str, float]] = []
        self._reload()

    def _reload(self) -> None:
        chunks: list[dict[str, str]] = []
        for path in sorted(self.knowledge_dir.glob("*.md")):
            document = path.stem
            section = "Document"
            current: list[str] = []
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.startswith("# ") and not current:
                    continue
                if line.startswith("## "):
                    if current:
                        chunks.append({
                            "id": f"{document}:{section}",
                            "document": path.name,
                            "section": section,
                            "text": "\n".join(current).strip(),
                        })
                    section = line.removeprefix("## ").strip()
                    current = []
                elif line.strip():
                    current.append(line.strip())
            if current:
                chunks.append({
                    "id": f"{document}:{section}",
                    "document": path.name,
                    "section": section,
                    "text": "\n".join(current).strip(),
                })

        self.chunks = [chunk for chunk in chunks if chunk["text"]]
        self._document_frequency = Counter()
        for chunk in self.chunks:
            self._document_frequency.update(set(tokenize(chunk["text"])))

        count = len(self.chunks)
        self._index = []
        for chunk in self.chunks:
            counts = Counter(tokenize(chunk["text"]))
            length = sum(counts.values())
            vector: dict[str, float] = {}
            for token, frequency in counts.items():
                tf = frequency / length if length else 0.0
                df = self._document_frequency[token]
                idf = math.log((count + 1) / (df + 1)) + 1
                vector[token] = tf * idf
            self._index.append(vector)

    @staticmethod
    def _vector(text: str, document_frequency: Counter[str], document_count: int) -> dict[str, float]:
        counts = Counter(tokenize(text))
        length = sum(counts.values())
        vector: dict[str, float] = {}
        for token, frequency in counts.items():
            tf = frequency / length if length else 0.0
            df = document_frequency[token]
            idf = math.log((document_count + 1) / (df + 1)) + 1
            vector[token] = tf * idf
        return vector

    @staticmethod
    def _cosine(left: dict[str, float], right: dict[str, float]) -> float:
        dot = sum(left.get(token, 0.0) * value for token, value in right.items())
        left_norm = math.sqrt(sum(value * value for value in left.values()))
        right_norm = math.sqrt(sum(value * value for value in right.values()))
        if not left_norm or not right_norm:
            return 0.0
        return dot / (left_norm * right_norm)

    def search(self, query: str, top_k: int = 5) -> list[RetrievedChunk]:
        if not self.chunks:
            return []
        query_vector = self._vector(query, self._document_frequency, len(self.chunks))
        ranked = [
            (self._cosine(query_vector, document_vector), index)
            for index, document_vector in enumerate(self._index)
        ]
        ranked.sort(key=lambda item: (-item[0], item[1]))
        results: list[RetrievedChunk] = []
        for score, index in ranked[:top_k]:
            chunk = self.chunks[index]
            results.append(RetrievedChunk(
                id=chunk["id"],
                document=chunk["document"],
                section=chunk["section"],
                text=chunk["text"],
                score=round(score, 6),
            ))
        return results
