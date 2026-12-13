import json
from pathlib import Path

from typing_project.reader import GramCounts, read_document


def build_graph(counts: GramCounts) -> dict[str, list[list[str | int]]]:
    graph: dict[str, list[list[str | int]]] = {}
    for pair, weight in counts.digram.items():
        if pair[0] != pair[1]:
            graph.setdefault(pair[0], []).append([pair[1], weight])
    return graph


def get_data(folder: Path, output_folder: Path) -> GramCounts:
    counts = GramCounts()
    for path in sorted(folder.iterdir()):
        if path.is_file() and path.suffix.lower() in {".txt", ".pdf"}:
            print(f"Reading: {path.name}")
            read_document(path, counts)

    data = {
        "monogram": dict(sorted(counts.monogram.items(), key=lambda item: item[1])),
        "digram": dict(sorted(counts.digram.items(), key=lambda item: item[1])),
    }
    with (output_folder / "data.json").open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)
    with (output_folder / "graph.json").open("w", encoding="utf-8") as file:
        json.dump(build_graph(counts), file, indent=4, sort_keys=True)
    return counts
