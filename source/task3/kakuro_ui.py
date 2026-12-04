"""PyGame interface that visualizes the team's Kakuro CSP solver.

The interface replays the trace recorded by KakuroSolver (record_trace=True):
domains of every variable, constraint propagation steps and the backtracking
search. Run with:  python kakuro_ui.py
"""

import re
import sys

import pygame
from kakuro_board import create_5x5_board, create_9x9_board
from kakuro_solver import KakuroSolver

WIN_W, WIN_H = 1120, 720
BOARD_X, BOARD_Y = 30, 90
PANEL_X = 700

BG = (245, 245, 248)
BLACK_CELL = (55, 55, 60)
WHITE_CELL = (255, 255, 255)
GRID = (150, 150, 155)
TEXT = (30, 30, 35)
MUTED = (120, 120, 128)
DECIDED = (20, 80, 200)
DEDUCED = (20, 130, 60)
REMOVED = (210, 50, 50)
RUN_OUTLINE = (30, 100, 220)

ACTION_COLORS = {
    "preprocess": (255, 220, 170),
    "assign": (190, 220, 255),
    "propagate": (255, 220, 170),
    "backtrack": (220, 190, 255),
    "solved": (190, 255, 200),
}

LEGEND = [
    ("assign", "Value assigned"),
    ("propagate", "Domain pruned"),
    ("backtrack", "Backtrack (undo)"),
    ("solved", "Solved"),
]

BOARDS = [("5x5 example", create_5x5_board), ("9x9 complex", create_9x9_board)]

# (label, use_preprocess, inference, use_heuristics)
CONFIGS = [
    ("Preproc + MAC + heuristics (full)", True, "mac", True),
    ("Preproc + FC + heuristics", True, "fc", True),
    ("Preproc + MAC (fixed order)", True, "mac", False),
    ("Preproc + FC (fixed order)", True, "fc", False),
    ("Plain backtracking", False, "none", False),
]

SPEEDS = [1, 2, 5, 10, 30, 100, 400]
RUN_PATTERN = re.compile(r"(?:REVISE-RUN|FC) ([HV]\d+)")


class Frame:
    """One replayable step: a trace record plus values derived from it."""

    def __init__(self, record, previous, runs_by_id, counters):
        self.action = record["action"]
        self.cell = record["cell"]
        self.value = record["value"]
        self.assignment = record["assignment"]
        self.domains = {pos: set(vals) for pos, vals in record["domains"].items()}
        self.detail = record["detail"]

        before = previous.domains if previous else {}
        self.changed = tuple(
            pos for pos, dom in self.domains.items() if before.get(pos) != dom
        )
        self.removed = {}
        for pos in self.changed:
            gone = before.get(pos, set()) - self.domains[pos]
            if gone:
                self.removed[pos] = gone

        match = RUN_PATTERN.search(self.detail)
        self.run = runs_by_id.get(match.group(1)) if match else None

        if self.action == "assign":
            counters["nodes"] += 1
        elif self.action == "backtrack":
            counters["backtracks"] += 1
        elif self.action == "propagate":
            counters["propagations"] += 1
        self.nodes = counters["nodes"]
        self.backtracks = counters["backtracks"]
        self.propagations = counters["propagations"]


def build_frames(board, trace):
    runs_by_id = {run.run_id: run for run in board.runs}
    counters = {"nodes": 0, "backtracks": 0, "propagations": 0}
    frames = []
    for record in trace:
        frames.append(
            Frame(record, frames[-1] if frames else None, runs_by_id, counters)
        )
    return frames


class Button:
    def __init__(self, rect, label, action):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.action = action

    def draw(self, surface, font, active=False):
        color = (200, 220, 255) if active else (225, 225, 232)
        pygame.draw.rect(surface, color, self.rect)
        pygame.draw.rect(surface, GRID, self.rect, 1)
        text = font.render(self.label, True, TEXT)
        surface.blit(
            text,
            (
                self.rect.x + (self.rect.w - text.get_width()) // 2,
                self.rect.y + (self.rect.h - text.get_height()) // 2,
            ),
        )

    def hit(self, pos):
        return self.rect.collidepoint(pos)


class BoardView:
    """Draws the board for one Frame."""

    def __init__(self, board, fonts):
        self.board = board
        self.fonts = fonts
        self.cell = min(100, 590 // max(board.rows, board.cols))

    def rect(self, r, c):
        return pygame.Rect(
            BOARD_X + c * self.cell, BOARD_Y + r * self.cell, self.cell, self.cell
        )

    def draw(self, surface, frame, show_domains):
        for r in range(self.board.rows):
            for c in range(self.board.cols):
                if (r, c) in self.board.cell_runs:
                    self._draw_white(surface, (r, c), frame, show_domains)
                else:
                    self._draw_black(surface, (r, c))
        if frame.run is not None:
            for cell in frame.run.cells:
                pygame.draw.rect(surface, RUN_OUTLINE, self.rect(*cell), 4)
            pygame.draw.rect(surface, RUN_OUTLINE, self.rect(*frame.run.clue_pos), 4)

    def _draw_black(self, surface, cell):
        rect = self.rect(*cell)
        pygame.draw.rect(surface, BLACK_CELL, rect)
        pygame.draw.rect(surface, GRID, rect, 1)
        value = self.board.grid[cell[0]][cell[1]]
        if isinstance(value, tuple):
            pygame.draw.line(
                surface, (200, 200, 205), rect.topleft, rect.bottomright, 1
            )
            down, right = value
            font = self.fonts["clue"]
            if right is not None:
                text = font.render(str(right), True, (255, 255, 255))
                surface.blit(text, (rect.right - text.get_width() - 4, rect.y + 3))
            if down is not None:
                text = font.render(str(down), True, (255, 255, 255))
                surface.blit(text, (rect.x + 4, rect.bottom - text.get_height() - 3))

    def _draw_white(self, surface, cell, frame, show_domains):
        rect = self.rect(*cell)
        color = WHITE_CELL
        if frame.action in ACTION_COLORS:
            if frame.action == "solved":
                color = ACTION_COLORS["solved"]
            elif cell == frame.cell or cell in frame.changed:
                color = ACTION_COLORS[frame.action]
        pygame.draw.rect(surface, color, rect)
        pygame.draw.rect(surface, GRID, rect, 1)

        digits = sorted(frame.domains[cell])
        if len(digits) == 1:
            ink = DECIDED if cell in frame.assignment else DEDUCED
            text = self.fonts["big"].render(str(digits[0]), True, ink)
            surface.blit(
                text,
                (
                    rect.x + (rect.w - text.get_width()) // 2,
                    rect.y + (rect.h - text.get_height()) // 2,
                ),
            )
            return
        if not show_domains:
            return
        removed = sorted(frame.removed.get(cell, ()))
        for d in sorted(set(digits) | set(removed)):
            col, row = (d - 1) % 3, (d - 1) // 3
            ink = MUTED if d in digits else REMOVED
            text = self.fonts["small"].render(str(d), True, ink)
            x = rect.x + (col * 2 + 1) * rect.w // 6 - text.get_width() // 2
            y = rect.y + (row * 2 + 1) * rect.h // 6 - text.get_height() // 2
            surface.blit(text, (x, y))


class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Kakuro CSP Visualizer")
        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        self.clock = pygame.time.Clock()
        self.fonts = {
            "title": pygame.font.SysFont("arial", 24, True),
            "ui": pygame.font.SysFont("arial", 16),
            "bold": pygame.font.SysFont("arial", 16, True),
            "clue": pygame.font.SysFont("arial", 14, True),
            "small": pygame.font.SysFont("arial", 15),
            "big": pygame.font.SysFont("arial", 34, True),
        }
        self.board_index = 0
        self.config_index = 0
        self.speed_idx = 2
        self.show_domains = True
        self.playing = False
        self.timer = 0.0
        self.buttons = self._make_buttons()
        self.load()

    # ---------- setup ----------
    def _make_buttons(self):
        x, y, w, h, gap = PANEL_X, 50, 96, 30, 8
        specs = [
            ("Play/Pause", self.toggle_play),
            ("Step", self.step_forward),
            ("Back", self.step_back),
            ("Solve", self.jump_to_end),
            ("Reset", self.reset),
            ("Slower", lambda: self.change_speed(-1)),
            ("Faster", lambda: self.change_speed(1)),
            ("Domains", self.toggle_domains),
            ("Config", self.next_config),
            ("Board", self.next_board),
        ]
        buttons = []
        for i, (label, action) in enumerate(specs):
            col, row = i % 4, i // 4
            buttons.append(
                Button((x + col * (w + gap), y + row * (h + gap), w, h), label, action)
            )
        return buttons

    def load(self):
        name, factory = BOARDS[self.board_index]
        label, preprocess, inference, heuristics = CONFIGS[self.config_index]
        self.board = factory()
        self.solver = KakuroSolver(
            self.board,
            use_preprocess=preprocess,
            inference=inference,
            use_heuristics=heuristics,
            timeout=5.0,
        )
        self.solution = self.solver.solve(record_trace=True)
        self.frames = build_frames(self.board, self.solver.trace)
        self.pos = 0
        self.playing = False
        self.view = BoardView(self.board, self.fonts)

    # ---------- stepping ----------
    def step_forward(self):
        if self.pos < len(self.frames) - 1:
            self.pos += 1
        else:
            self.playing = False

    def step_back(self):
        self.playing = False
        if self.pos > 0:
            self.pos -= 1

    def reset(self):
        self.playing = False
        self.pos = 0

    def jump_to_end(self):
        self.playing = False
        self.pos = len(self.frames) - 1

    def toggle_play(self):
        if self.pos >= len(self.frames) - 1:
            self.pos = 0
        self.playing = not self.playing

    def change_speed(self, delta):
        self.speed_idx = max(0, min(len(SPEEDS) - 1, self.speed_idx + delta))

    def toggle_domains(self):
        self.show_domains = not self.show_domains

    def next_config(self):
        self.config_index = (self.config_index + 1) % len(CONFIGS)
        self.load()

    def next_board(self):
        self.board_index = (self.board_index + 1) % len(BOARDS)
        self.load()

    # ---------- input ----------
    def handle(self, event):
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for button in self.buttons:
                if button.hit(event.pos):
                    button.action()
        if event.type == pygame.KEYDOWN:
            keys = {
                pygame.K_SPACE: self.toggle_play,
                pygame.K_RIGHT: self.step_forward,
                pygame.K_LEFT: self.step_back,
                pygame.K_UP: lambda: self.change_speed(1),
                pygame.K_DOWN: lambda: self.change_speed(-1),
                pygame.K_r: self.reset,
                pygame.K_d: self.toggle_domains,
                pygame.K_c: self.next_config,
                pygame.K_b: self.next_board,
                pygame.K_s: self.jump_to_end,
            }
            action = keys.get(event.key)
            if action:
                action()
            if event.key == pygame.K_ESCAPE:
                return False
        return True

    def update(self, dt):
        if not self.playing:
            return
        self.timer += dt
        interval = 1.0 / SPEEDS[self.speed_idx]
        while self.timer >= interval and self.playing:
            self.timer -= interval
            self.step_forward()

    # ---------- drawing ----------
    def draw_text(self, text, pos, font="ui", color=TEXT):
        self.screen.blit(self.fonts[font].render(text, True, color), pos)

    def wrap(self, text, font, width):
        lines, line = [], ""
        for word in text.split():
            trial = (line + " " + word).strip()
            if self.fonts[font].render(trial, True, TEXT).get_width() <= width:
                line = trial
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)
        return lines

    def draw_panel(self, frame):
        x = PANEL_X
        self.draw_text("Kakuro CSP Visualizer", (BOARD_X, 20), "title")
        self.draw_text(
            "%s | %s" % (BOARDS[self.board_index][0], CONFIGS[self.config_index][0]),
            (BOARD_X, 55),
            "bold",
        )
        for button in self.buttons:
            active = (button.label == "Play/Pause" and self.playing) or (
                button.label == "Domains" and self.show_domains
            )
            button.draw(self.screen, self.fonts["ui"], active)

        y = 170
        self.draw_text(
            "Step %d / %d, speed %d steps/s"
            % (self.pos + 1, len(self.frames), SPEEDS[self.speed_idx]),
            (x, y),
            "bold",
        )
        y += 26
        self.draw_text(
            "Assignments: %d    Backtracks: %d" % (frame.nodes, frame.backtracks),
            (x, y),
        )
        y += 22
        self.draw_text(
            "Propagation steps: %d    Decision depth: %d"
            % (frame.propagations, len(frame.assignment)),
            (x, y),
        )
        y += 22
        if self.solver.timed_out:
            status = "solver timed out"
        elif self.solution is None:
            status = "no solution"
        else:
            status = "solution found in %.2f ms" % self.solver.elapsed_ms
        self.draw_text("Solver: " + status, (x, y))

        y += 34
        self.draw_text("Current step: " + frame.action, (x, y), "bold")
        y += 24
        for line in self.wrap(frame.detail, "ui", WIN_W - x - 20):
            self.draw_text(line, (x, y))
            y += 20

        y += 12
        self.draw_text("Recent log", (x, y), "bold")
        y += 24
        for item in self.frames[max(0, self.pos - 9) : self.pos + 1]:
            self.draw_text(
                item.action[:10].ljust(10) + " " + item.detail[:46],
                (x, y),
                "ui",
                TEXT if item is frame else MUTED,
            )
            y += 19

        y = WIN_H - 20 - 20 * 2
        for i, (kind, label) in enumerate(LEGEND):
            col, row = i % 2, i // 2
            box = pygame.Rect(x + col * 190, y + row * 22, 16, 16)
            pygame.draw.rect(self.screen, ACTION_COLORS[kind], box)
            pygame.draw.rect(self.screen, GRID, box, 1)
            self.draw_text(label, (box.right + 6, box.y - 1), "ui")
        self.draw_text(
            "Keys: Space play, Left/Right step, Up/Down speed, S end, "
            "R reset, D domains, C config, B board",
            (BOARD_X, WIN_H - 28),
            "ui",
            MUTED,
        )

    def draw(self):
        self.screen.fill(BG)
        frame = self.frames[self.pos]
        self.view.draw(self.screen, frame, self.show_domains)
        self.draw_panel(frame)
        pygame.display.flip()

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(60) / 1000.0
            for event in pygame.event.get():
                running = self.handle(event) and running
            self.update(dt)
            self.draw()
        pygame.quit()


def main():
    App().run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
