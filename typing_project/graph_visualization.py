import math
from pathlib import Path

import pygame

from typing_project.reader import GramCounts, count_text

BACKGROUND = (21, 26, 38)
PANEL = (31, 39, 55)
TEXT = (235, 239, 247)
MUTED = (167, 180, 199)
ACCENT = (86, 190, 217)
EDGE = (85, 112, 145)


class GraphVisualization:
    def __init__(self, documents: GramCounts, image_folder: Path):
        self.documents = documents
        self.live = GramCounts()
        self.typed_text = ""
        self.mode = "documents"
        self.image_folder = image_folder

    def set_text(self, text: str) -> None:
        self.typed_text = text
        self.live = count_text(text)

    @property
    def counts(self) -> GramCounts:
        return self.documents if self.mode == "documents" else self.live

    def draw_histogram(self, size: tuple[int, int]) -> pygame.Surface:
        surface = pygame.Surface(size)
        surface.fill(PANEL)
        width, height = size
        font = pygame.font.Font(None, 22)
        surface.blit(font.render("Digram frequencies", True, TEXT), (12, 10))
        pairs = sorted(self.counts.digram.items(), key=lambda item: (-item[1], item[0]))
        if not pairs:
            surface.blit(font.render("No digrams yet", True, MUTED), (12, 42))
            return surface
        left, top, bottom = 12, 40, height - 24
        available = max(1, width - 24)
        maximum = pairs[0][1]
        for index, (_, value) in enumerate(pairs):
            x1 = left + index * available // len(pairs)
            x2 = left + (index + 1) * available // len(pairs)
            bar_height = max(1, int((bottom - top) * value / maximum))
            pygame.draw.rect(surface, ACCENT, (x1, bottom - bar_height, max(1, x2 - x1 - 1), bar_height))
        surface.blit(font.render(f"{len(pairs)} pairs  |  max {maximum}", True, MUTED), (12, height - 20))
        return surface

    def draw_graph(self, size: tuple[int, int]) -> pygame.Surface:
        surface = pygame.Surface(size)
        surface.fill(PANEL)
        width, height = size
        font = pygame.font.Font(None, 22)
        surface.blit(font.render("Character relationships", True, TEXT), (12, 10))
        nodes = sorted(self.counts.monogram)
        if not nodes:
            surface.blit(font.render("No characters yet", True, MUTED), (12, 42))
            return surface
        radius = max(1, min(width - 50, height - 80) // 2)
        center = (width // 2, (height + 30) // 2)
        positions = {
            node: (
                round(center[0] + radius * math.cos(2 * math.pi * index / len(nodes) - math.pi / 2)),
                round(center[1] + radius * math.sin(2 * math.pi * index / len(nodes) - math.pi / 2)),
            )
            for index, node in enumerate(nodes)
        }
        max_weight = max(self.counts.digram.values(), default=1)
        for pair, weight in self.counts.digram.items():
            if pair[0] != pair[1]:
                line_width = max(1, min(5, round(5 * weight / max_weight)))
                pygame.draw.line(surface, EDGE, positions[pair[0]], positions[pair[1]], line_width)
        for node, position in positions.items():
            pygame.draw.circle(surface, ACCENT, position, 12)
            label = font.render(node, True, BACKGROUND)
            surface.blit(label, label.get_rect(center=position))
        return surface

    def save_images(self, histogram: pygame.Surface, graph: pygame.Surface) -> None:
        self.image_folder.mkdir(parents=True, exist_ok=True)
        pygame.image.save(histogram, str(self.image_folder / "Histogram.png"))
        pygame.image.save(graph, str(self.image_folder / "SpringGraph.png"))

    def run(self) -> None:
        pygame.init()
        try:
            screen = pygame.display.set_mode((1100, 700), pygame.RESIZABLE)
            pygame.display.set_caption("Typing Project")
            font = pygame.font.Font(None, 24)
            clock = pygame.time.Clock()
            pygame.key.start_text_input()
            running = True
            save = True
            chart_key = None
            histogram = None
            graph = None
            while running:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                    elif event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_TAB:
                            self.mode = "live" if self.mode == "documents" else "documents"
                        elif event.key == pygame.K_s and event.mod & pygame.KMOD_CTRL:
                            save = True
                        elif self.mode == "live":
                            if event.key == pygame.K_BACKSPACE:
                                self.set_text(self.typed_text[:-1])
                            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                                self.set_text(self.typed_text + "\n")
                    elif event.type == pygame.TEXTINPUT and self.mode == "live":
                        if not pygame.key.get_mods() & pygame.KMOD_CTRL:
                            self.set_text(self.typed_text + event.text)

                width, height = screen.get_size()
                screen.fill(BACKGROUND)
                title = f"Mode: {self.mode}   |   Tab: switch mode   |   Ctrl+S: save charts"
                screen.blit(font.render(title, True, TEXT), (16, 14))
                chart_height = max(100, height - 180)
                chart_width = max(100, (width - 48) // 2)
                new_chart_key = (self.mode, self.typed_text if self.mode == "live" else None, chart_width, chart_height)
                if new_chart_key != chart_key or histogram is None or graph is None:
                    histogram = self.draw_histogram((chart_width, chart_height))
                    graph = self.draw_graph((chart_width, chart_height))
                    chart_key = new_chart_key
                screen.blit(histogram, (16, 48))
                screen.blit(graph, (32 + chart_width, 48))
                prompt = "Type here:" if self.mode == "live" else "Press Tab to type and analyze text live."
                screen.blit(font.render(prompt, True, MUTED), (16, height - 112))
                if self.mode == "live":
                    preview = self.typed_text[-512:].replace("\n", "  ")
                    while preview and font.size(preview)[0] > width - 32:
                        preview = preview[1:]
                    screen.blit(font.render(preview or "(start typing)", True, TEXT), (16, height - 80))
                if save:
                    self.save_images(histogram, graph)
                    save = False
                pygame.display.flip()
                clock.tick(60)
        finally:
            pygame.quit()
