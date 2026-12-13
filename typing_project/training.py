"""Download Project Gutenberg books and train a keyboard layout model."""
from __future__ import annotations

import argparse
import json
import re
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

import numpy as np

from typing_project.optimizer import (
    COLS,
    KEYS,
    cost,
    distance_matrix,
    effort_vector,
    format_layout,
    load_frequencies,
    optimize,
)
from typing_project.reader import GramCounts, count_text

DEFAULT_BOOK_IDS = (11, 84, 1342, 1661, 2701)
BOOK_URL = "https://www.gutenberg.org/cache/epub/{book_id}/pg{book_id}.txt"
START_MARKER = re.compile(
    r"^\s*\*{3}\s*START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK.*?\*{3}\s*$",
    re.IGNORECASE | re.MULTILINE,
)
END_MARKER = re.compile(
    r"^\s*\*{3}\s*END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK.*?\*{3}\s*$",
    re.IGNORECASE | re.MULTILINE,
)
TITLE = re.compile(r"^Title:\s*(.+)$", re.IGNORECASE | re.MULTILINE)


def extract_gutenberg_text(download: str) -> tuple[str, str]:
    """Return the body and title without Gutenberg's license wrapper."""
    title_match = TITLE.search(download)
    title = title_match.group(1).strip() if title_match else "Unknown title"
    start_match = START_MARKER.search(download)
    if start_match is None:
        raise ValueError("Downloaded text is missing the Project Gutenberg start marker.")
    end_match = END_MARKER.search(download, start_match.end())
    if end_match is None:
        raise ValueError("Downloaded text is missing the Project Gutenberg end marker.")
    body = download[start_match.end():end_match.start()].strip()
    if not body:
        raise ValueError("Downloaded Project Gutenberg book has no body text.")
    return body, title


def scrape_book(book_id: int, corpus_folder: Path, force: bool = False) -> dict[str, str | int]:
    """Download one UTF-8 text edition, using the local corpus as a cache."""
    corpus_folder.mkdir(parents=True, exist_ok=True)
    destination = corpus_folder / f"pg{book_id}.txt"
    metadata_path = corpus_folder / f"pg{book_id}.json"
    url = BOOK_URL.format(book_id=book_id)
    if force or not destination.exists():
        request = Request(url, headers={"User-Agent": "TypingProject/1.0"})
        with urlopen(request, timeout=60) as response:
            download = response.read().decode("utf-8-sig", errors="strict")
        body, title = extract_gutenberg_text(download)
        destination.write_text(body, encoding="utf-8")
        metadata_path.write_text(
            json.dumps({"title": title}, ensure_ascii=False), encoding="utf-8"
        )
        print(f"Downloaded: {title} (#{book_id})")
    else:
        body = destination.read_text(encoding="utf-8")
        if metadata_path.exists():
            title = str(json.loads(metadata_path.read_text(encoding="utf-8"))["title"])
        else:
            title = destination.stem
        print(f"Using cached book #{book_id}")

    counts = count_text(body)
    return {
        "id": book_id,
        "title": title,
        "url": url,
        "characters": sum(counts.monogram.values()),
    }


def merge_counts(paths: list[Path]) -> GramCounts:
    counts = GramCounts()
    for path in paths:
        book_counts = count_text(path.read_text(encoding="utf-8"))
        for key, value in book_counts.monogram.items():
            counts.monogram[key] = counts.monogram.get(key, 0) + value
        for pair, value in book_counts.digram.items():
            counts.digram[pair] = counts.digram.get(pair, 0) + value
    return counts


def qwerty_assignment() -> np.ndarray:
    qwerty = "qwertyuiopasdfghjkl;zxcvbnm,./"
    return np.array([qwerty.index(key) for key in KEYS])


def train_model(
    counts: GramCounts,
    books: list[dict[str, str | int]],
    steps: int,
    restarts: int,
    seed: int,
) -> dict:
    frequency_data = {
        "monogram": dict(sorted(counts.monogram.items())),
        "digram": dict(sorted(counts.digram.items())),
    }
    with tempfile.TemporaryDirectory() as temporary_folder:
        temporary_path = Path(temporary_folder) / "frequencies.json"
        temporary_path.write_text(json.dumps(frequency_data), encoding="utf-8")
        mono, weights = load_frequencies(temporary_path)

    assign, optimized_cost, _ = optimize(
        mono, weights, steps=steps, restarts=restarts, seed=seed
    )
    dist, effort = distance_matrix(), effort_vector()
    qwerty_cost = cost(qwerty_assignment(), mono, weights, dist, effort)
    layout_rows = [row.split() for row in format_layout(assign).splitlines()]
    return {
        "schemaVersion": 1,
        "type": "keyboard-layout",
        "keys": "".join(KEYS),
        "layout": layout_rows,
        "metrics": {
            "optimizedCost": optimized_cost,
            "qwertyCost": qwerty_cost,
            "improvement": 1 - optimized_cost / qwerty_cost,
            "characters": sum(counts.monogram.values()),
            "uniqueDigrams": len(counts.digram),
        },
        "training": {
            "algorithm": "relaxed-gradient-descent",
            "steps": steps,
            "restarts": restarts,
            "seed": seed,
        },
        "corpus": {
            "source": "Project Gutenberg",
            "books": books,
        },
        "frequencies": frequency_data,
    }


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--book-id",
        type=int,
        action="append",
        dest="book_ids",
        help="Project Gutenberg ebook ID; repeat to select multiple books.",
    )
    parser.add_argument(
        "--corpus-folder", type=Path, default=root / "data" / "corpus" / "gutenberg"
    )
    parser.add_argument("--output", type=Path, default=root / "web" / "data" / "model.json")
    parser.add_argument("--force-download", action="store_true")
    parser.add_argument("--steps", type=int, default=400)
    parser.add_argument("--restarts", type=int, default=10)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    corpus_folder = args.corpus_folder
    if not corpus_folder.is_absolute():
        corpus_folder = root / corpus_folder
    output = args.output if args.output.is_absolute() else root / args.output
    books = [
        scrape_book(book_id, corpus_folder, args.force_download)
        for book_id in (args.book_ids or DEFAULT_BOOK_IDS)
    ]
    counts = merge_counts([corpus_folder / f"pg{book['id']}.txt" for book in books])
    model = train_model(counts, books, args.steps, args.restarts, args.seed)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(model, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        f"Saved {output.name}: {model['metrics']['characters']:,} characters "
        f"from {len(books)} books"
    )
    print("\n".join(" ".join(row) for row in model["layout"]))


if __name__ == "__main__":
    main()
