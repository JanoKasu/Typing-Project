import re
from dataclasses import dataclass, field
from pathlib import Path

from PyPDF2 import PdfReader


@dataclass
class GramCounts:
    monogram: dict[str, int] = field(default_factory=dict)
    digram: dict[str, int] = field(default_factory=dict)

    def add_line(self, text: str) -> None:
        # Preserve the original filtering and line/page boundaries.
        text = re.sub(r"[^a-z,./;]", "", text.lower())
        for char in text:
            self.monogram[char] = self.monogram.get(char, 0) + 1
        for first, second in zip(text, text[1:]):
            pair = first + second
            reverse = second + first
            key = reverse if reverse in self.digram else pair
            self.digram[key] = self.digram.get(key, 0) + 1


def count_text(text: str) -> GramCounts:
    counts = GramCounts()
    for line in text.splitlines():
        counts.add_line(line)
    return counts


def read_document(path: Path, counts: GramCounts) -> None:
    if path.suffix.lower() == ".txt":
        with path.open(encoding="utf-8") as file:
            for line in file:
                counts.add_line(line)
    elif path.suffix.lower() == ".pdf":
        with path.open("rb") as file:
            for page in PdfReader(file).pages:
                counts.add_line(page.extract_text() or "")
    else:
        raise ValueError(f"Unsupported document type: {path}")
