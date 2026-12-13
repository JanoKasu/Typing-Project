import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame
from PyPDF2 import PdfWriter

from typing_project.graph_visualization import GraphVisualization
from typing_project.layout_manager import get_data
from typing_project.reader import count_text
from typing_project.training import extract_gutenberg_text, train_model


class AnalysisTests(unittest.TestCase):
    def test_filtering_reverse_pairs_and_line_boundaries(self):
        counts = count_text("Ab ba!\nA c")
        self.assertEqual(counts.monogram, {"a": 3, "b": 2, "c": 1})
        self.assertEqual(counts.digram, {"ab": 2, "bb": 1, "ac": 1})

    def test_documents_and_json_exports(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            documents = root / "files"
            documents.mkdir()
            (documents / "first.TXT").write_text("ab\nba", encoding="utf-8")
            (documents / "ignore.md").write_text("ignored", encoding="utf-8")
            counts = get_data(documents, root)
            self.assertEqual(counts.digram, {"ab": 2})
            self.assertEqual(json.loads((root / "data.json").read_text()), {
                "monogram": {"a": 2, "b": 2},
                "digram": {"ab": 2},
            })
            self.assertEqual(json.loads((root / "graph.json").read_text()), {"a": [["b", 2]]})

    def test_empty_document_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            counts = get_data(root, root)
            self.assertEqual(counts.digram, {})
            self.assertEqual(json.loads((root / "graph.json").read_text()), {})

    def test_pdf_with_no_extractable_text(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            documents = root / "files"
            documents.mkdir()
            writer = PdfWriter()
            writer.add_blank_page(width=100, height=100)
            with (documents / "blank.pdf").open("wb") as file:
                writer.write(file)
            counts = get_data(documents, root)
            self.assertEqual(counts.monogram, {})

    def test_gutenberg_text_extraction_omits_license_wrapper(self):
        download = (
            "Title: Example Book\n"
            "License text before the book\n"
            "*** START OF THE PROJECT GUTENBERG EBOOK EXAMPLE ***\n"
            "The actual book.\n"
            "*** END OF THE PROJECT GUTENBERG EBOOK EXAMPLE ***\n"
            "License text after the book"
        )
        self.assertEqual(
            extract_gutenberg_text(download), ("The actual book.", "Example Book")
        )

    def test_trained_model_is_a_complete_layout(self):
        counts = count_text("the quick brown fox jumps over the lazy dog")
        model = train_model(
            counts,
            [{"id": 1, "title": "Example", "url": "https://example.test", "characters": 35}],
            steps=2,
            restarts=1,
            seed=0,
        )
        layout = [key for row in model["layout"] for key in row]
        self.assertEqual(len(model["layout"]), 3)
        self.assertTrue(all(len(row) == 10 for row in model["layout"]))
        self.assertEqual(set(layout), set(model["keys"]))
        self.assertEqual(model["metrics"]["characters"], sum(counts.monogram.values()))


class VisualizationTests(unittest.TestCase):
    def test_live_events_and_exports_do_not_change_documents(self):
        documents = count_text("document")
        with tempfile.TemporaryDirectory() as directory:
            app = GraphVisualization(documents, Path(directory))
            events = [
                [],
                [
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB, mod=0),
                    pygame.event.Event(pygame.TEXTINPUT, text="abba"),
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_BACKSPACE, mod=0),
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0),
                    pygame.event.Event(pygame.TEXTINPUT, text="c"),
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_s, mod=pygame.KMOD_CTRL),
                ],
                [pygame.event.Event(pygame.QUIT)],
            ]
            with (
                patch("pygame.event.get", side_effect=events),
                patch("pygame.key.get_mods", return_value=0),
                patch.object(app, "save_images", wraps=app.save_images) as save_images,
            ):
                app.run()
            self.assertEqual(app.typed_text, "abb\nc")
            self.assertEqual(app.live.digram, {"ab": 1, "bb": 1})
            self.assertEqual(documents, count_text("document"))
            self.assertEqual(save_images.call_count, 2)
            self.assertIs(app.counts, app.live)
            app.mode = "documents"
            self.assertIs(app.counts, documents)
            self.assertTrue((Path(directory) / "Histogram.png").is_file())
            self.assertTrue((Path(directory) / "SpringGraph.png").is_file())


if __name__ == "__main__":
    unittest.main()
