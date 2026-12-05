import argparse
import subprocess
import sys
from pathlib import Path
from typing import Optional

import pygame

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from task2.agent_loader import (
    builtin_agent_specs,
    discover_maps,
    load_external_agent,
)
from task2.agents import TankAgent
from task2.engine import Action, GameMap, GameState

WIN_W, WIN_H = 1120, 720
BOARD_X, BOARD_Y = 30, 56
BOARD_MAX = 608
PANEL_X = 665
LOG_VISIBLE = 8

BG = (22, 24, 30)
ARENA_BG = (30, 34, 42)
GRID_LINE = (46, 52, 64)
PANEL_CARD = (32, 36, 46)
BORDER = (72, 80, 96)
TEXT = (235, 238, 244)
MUTED = (150, 158, 174)

P0_COLOR = (70, 175, 255)
P0_DARK = (32, 95, 150)
P1_COLOR = (255, 115, 90)
P1_DARK = (155, 58, 44)
BULLET_COLORS = ((180, 230, 255), (255, 210, 140))

WALL_COLORS = {
    3: (178, 92, 54),
    2: (146, 74, 46),
    1: (110, 58, 40),
}

SPEEDS = [1, 2, 4, 8, 15]


class Button:
    def __init__(self, rect, label: str, action) -> None:
        self.rect = pygame.Rect(rect)
        self.label = label
        self.action = action

    def draw(self, surface, font, active: bool = False) -> None:
        fill = (60, 115, 175) if active else (46, 52, 66)
        pygame.draw.rect(surface, fill, self.rect, border_radius=4)
        pygame.draw.rect(surface, BORDER, self.rect, 1, border_radius=4)
        txt = font.render(self.label, True, TEXT)
        surface.blit(
            txt,
            (
                self.rect.x + (self.rect.w - txt.get_width()) // 2,
                self.rect.y + (self.rect.h - txt.get_height()) // 2,
            ),
        )

    def hit(self, pos) -> bool:
        return self.rect.collidepoint(pos)


class BoardRenderer:
    def __init__(self, state: GameState, fonts: dict) -> None:
        self.fonts = fonts
        self.cell = min(84, BOARD_MAX // max(state.width, state.height))
        self.grid_w = self.cell * state.width
        self.grid_h = self.cell * state.height
        self.ox = BOARD_X + (BOARD_MAX - self.grid_w) // 2
        self.oy = BOARD_Y + (BOARD_MAX - self.grid_h) // 2

    def cell_rect(self, x: int, y: int) -> pygame.Rect:
        return pygame.Rect(
            self.ox + x * self.cell,
            self.oy + y * self.cell,
            self.cell,
            self.cell,
        )

    def draw(self, surface, state: GameState) -> None:
        outer = pygame.Rect(self.ox - 2, self.oy - 2, self.grid_w + 4, self.grid_h + 4)
        pygame.draw.rect(surface, ARENA_BG, outer)
        pygame.draw.rect(surface, BORDER, outer, 2)

        for x in range(state.width):
            for y in range(state.height):
                pygame.draw.rect(surface, GRID_LINE, self.cell_rect(x, y), 1)

        for (wx, wy), hp in state.walls.items():
            self._draw_wall(surface, wx, wy, hp)

        for base in state.bases:
            if base.hp > 0:
                self._draw_base(surface, base)

        for tank in state.tanks:
            if tank.hp > 0:
                self._draw_tank(surface, tank)

        for bullet in state.bullets:
            self._draw_bullet(surface, bullet)

    def _draw_wall(self, surface, x: int, y: int, hp: int) -> None:
        r = self.cell_rect(x, y).inflate(-4, -4)
        color = WALL_COLORS.get(hp, WALL_COLORS[1])
        pygame.draw.rect(surface, color, r, border_radius=3)
        mid_y = r.y + r.h // 2
        pygame.draw.line(surface, (65, 34, 24), (r.left, mid_y), (r.right, mid_y), 1)
        pygame.draw.line(
            surface, (65, 34, 24), (r.centerx, r.top), (r.centerx, mid_y), 1
        )
        txt = self.fonts["tiny"].render(str(hp), True, (245, 225, 200))
        surface.blit(
            txt, (r.right - txt.get_width() - 3, r.bottom - txt.get_height() - 1)
        )

    def _draw_base(self, surface, base) -> None:
        r = self.cell_rect(base.x, base.y).inflate(-4, -4)
        fill = P0_DARK if base.player_id == 0 else P1_DARK
        edge = P0_COLOR if base.player_id == 0 else P1_COLOR
        pygame.draw.rect(surface, fill, r, border_radius=5)
        pygame.draw.rect(surface, edge, r, 2, border_radius=5)
        label = "A" if base.player_id == 0 else "B"
        txt = self.fonts["bold"].render(f"{label}:{base.hp}", True, TEXT)
        surface.blit(
            txt,
            (r.centerx - txt.get_width() // 2, r.centery - txt.get_height() // 2),
        )

    def _draw_tank(self, surface, tank) -> None:
        r = self.cell_rect(tank.x, tank.y)
        body = r.inflate(-10, -10)
        color = P0_COLOR if tank.player_id == 0 else P1_COLOR
        dark = P0_DARK if tank.player_id == 0 else P1_DARK

        pygame.draw.rect(surface, dark, body, border_radius=6)
        pygame.draw.rect(surface, color, body.inflate(-4, -4), border_radius=4)

        cx, cy = r.center
        bx = cx + tank.facing.dx * (self.cell // 2 - 3)
        by = cy + tank.facing.dy * (self.cell // 2 - 3)
        pygame.draw.line(surface, TEXT, (cx, cy), (bx, by), max(4, self.cell // 9))
        pygame.draw.circle(surface, dark, (cx, cy), max(4, self.cell // 6))

        hp_txt = self.fonts["tiny"].render(str(tank.hp), True, (15, 18, 24))
        surface.blit(
            hp_txt,
            (cx - hp_txt.get_width() // 2, cy - hp_txt.get_height() // 2),
        )

    def _draw_bullet(self, surface, bullet) -> None:
        r = self.cell_rect(bullet.x, bullet.y)
        cx, cy = r.center
        color = BULLET_COLORS[bullet.owner]
        pygame.draw.circle(surface, color, (cx, cy), max(4, self.cell // 8))
        tx = cx - bullet.direction.dx * (self.cell // 4)
        ty = cy - bullet.direction.dy * (self.cell // 4)
        pygame.draw.line(surface, color, (cx, cy), (tx, ty), 2)


class TankBattleApp:
    def __init__(
        self,
        map_path: Optional[str] = None,
        p0_ext: Optional[str] = None,
        p1_ext: Optional[str] = None,
        p0_idx: int = 0,
        p1_idx: int = 4,
        autoplay: bool = False,
    ) -> None:
        pygame.init()
        pygame.display.set_caption("Tank Battle - Adversarial Search Arena")
        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        self.clock = pygame.time.Clock()
        self.fonts = {
            "title": pygame.font.SysFont("arial", 22, True),
            "bold": pygame.font.SysFont("arial", 15, True),
            "ui": pygame.font.SysFont("arial", 14),
            "tiny": pygame.font.SysFont("arial", 12, True),
        }

        self.maps = discover_maps()
        self.map_idx = 0
        if map_path:
            target = Path(map_path).resolve()
            if target.is_file():
                if target not in self.maps:
                    self.maps.insert(0, target)
                self.map_idx = self.maps.index(target)

        self.specs = builtin_agent_specs()
        self.agent_idx = [p0_idx % len(self.specs), p1_idx % len(self.specs)]
        self.ext_paths: list[Optional[Path]] = [
            Path(p0_ext).resolve() if p0_ext else None,
            Path(p1_ext).resolve() if p1_ext else None,
        ]
        self.agents: list[Optional[TankAgent]] = [None, None]
        self.agent_labels = ["", ""]
        self.last_actions: list[str] = ["-", "-"]
        self.pending_human: list[Optional[Action]] = [None, None]
        self.logs: list[str] = []
        self.log_scroll = 0
        self.status_msg = ""

        self.speed_idx = 2
        self.playing = autoplay
        self.timer = 0.0
        self.buttons = self._make_buttons()
        self.reset_match()

    def _make_buttons(self) -> list[Button]:
        x, w, h, gap = PANEL_X, 100, 30, 8
        row1 = [
            ("Play/Pause", self.toggle_play),
            ("Step", self.step_once),
            ("Reset", self.reset_match),
            ("Map", self.next_map),
        ]
        row2 = [
            ("Speed -", lambda: self.change_speed(-1)),
            ("Speed +", lambda: self.change_speed(1)),
            ("P1 Agent", lambda: self.cycle_agent(0)),
            ("P2 Agent", lambda: self.cycle_agent(1)),
        ]
        buttons = []
        for r_idx, row in enumerate((row1, row2)):
            for c_idx, (label, fn) in enumerate(row):
                rect = (x + c_idx * (w + gap), 20 + r_idx * (h + gap), w, h)
                buttons.append(Button(rect, label, fn))

        bw = 208
        buttons.append(
            Button(
                (x, 96, bw, 28), "Load P1 External .py", lambda: self.pick_external(0)
            )
        )
        buttons.append(
            Button(
                (x + bw + gap, 96, bw, 28),
                "Load P2 External .py",
                lambda: self.pick_external(1),
            )
        )
        return buttons

    def _build_agent(self, pid: int) -> None:
        if self.ext_paths[pid] is not None:
            try:
                agent = load_external_agent(self.ext_paths[pid])
                self.agents[pid] = agent
                self.agent_labels[pid] = agent.name
                self.status_msg = f"Loaded P{pid + 1}: {self.ext_paths[pid].name}"
                return
            except Exception as exc:
                self.status_msg = f"Load error P{pid + 1}: {exc}"
                self.ext_paths[pid] = None

        label, factory = self.specs[self.agent_idx[pid]]
        self.agents[pid] = factory()
        self.agent_labels[pid] = label

    def reset_match(self) -> None:
        game_map = GameMap.from_file(self.maps[self.map_idx])
        self.state = GameState.from_map(game_map, max_cycles=200)
        self.renderer = BoardRenderer(self.state, self.fonts)
        self.status_msg = ""
        self._build_agent(0)
        self._build_agent(1)
        self.last_actions = ["-", "-"]
        self.pending_human = [None, None]
        self.logs = []
        self.log_scroll = 0
        self.timer = 0.0
        if self.agents[0] is None or self.agents[1] is None:
            self.playing = False

    def toggle_play(self) -> None:
        if self.state.is_terminal():
            self.reset_match()
        if self.agents[0] is None or self.agents[1] is None:
            self.status_msg = "Human mode active: use keyboard to step."
            self.playing = False
            return
        self.playing = not self.playing

    def change_speed(self, delta: int) -> None:
        self.speed_idx = max(0, min(len(SPEEDS) - 1, self.speed_idx + delta))

    def scroll_logs(self, delta: int) -> None:
        max_scroll = max(0, len(self.logs) - LOG_VISIBLE)
        self.log_scroll = max(0, min(max_scroll, self.log_scroll + delta))

    def next_map(self) -> None:
        self.map_idx = (self.map_idx + 1) % len(self.maps)
        self.playing = False
        self.reset_match()

    def cycle_agent(self, pid: int) -> None:
        self.ext_paths[pid] = None
        self.agent_idx[pid] = (self.agent_idx[pid] + 1) % len(self.specs)
        self.playing = False
        self.reset_match()

    def pick_external(self, pid: int) -> None:
        self.playing = False
        try:
            init_dir = str(Path(__file__).resolve().parent)
            if sys.platform == "darwin":
                script = (
                    f"POSIX path of (choose file "
                    f'default location POSIX file "{init_dir}" '
                    f'with prompt "Select External Bot (.py) for Player {pid + 1}")'
                )
                res = subprocess.run(
                    ["osascript", "-e", script],
                    capture_output=True,
                    text=True,
                )
                chosen = res.stdout.strip() if res.returncode == 0 else ""
            else:
                code = (
                    "import tkinter as tk; from tkinter import filedialog; "
                    "r = tk.Tk(); r.withdraw(); r.attributes('-topmost', True); "
                    f"p = filedialog.askopenfilename(title='Select External Bot (.py) for Player {pid + 1}', "
                    f"initialdir={init_dir!r}, filetypes=[('Python files', '*.py')]); "
                    "r.destroy(); print(p)"
                )
                res = subprocess.run(
                    [sys.executable, "-c", code],
                    capture_output=True,
                    text=True,
                )
                chosen = res.stdout.strip() if res.returncode == 0 else ""
            if chosen:
                if not chosen.lower().endswith(".py"):
                    self.status_msg = "Please select a .py file."
                    return
                self.ext_paths[pid] = Path(chosen).resolve()
                self.reset_match()
        except Exception as exc:
            self.status_msg = f"File dialog unavailable: {exc}"

    def step_once(self) -> None:
        if self.state.is_terminal():
            self.playing = False
            return

        chosen: list[Optional[Action]] = [None, None]
        for pid in (0, 1):
            agent = self.agents[pid]
            if agent is None:
                if self.pending_human[pid] is None:
                    self.status_msg = f"Waiting for Player {pid + 1} keyboard input."
                    return
                chosen[pid] = self.pending_human[pid]
            else:
                chosen[pid] = agent.choose_action(self.state, pid)

        a0, a1 = chosen[0], chosen[1]
        self.pending_human = [None, None]
        self.state = self.state.step_cycle(a0, a1)
        self.last_actions = [a0.value, a1.value]
        self.logs.append(
            f"C{self.state.cycle:03d} | P1: {a0.value:<10} | P2: {a1.value}"
        )
        if self.log_scroll > 0:
            self.log_scroll += 1

        if self.state.is_terminal():
            self.playing = False
            win = self.state.winner()
            if win is None:
                self.status_msg = f"Draw at cycle {self.state.cycle}."
            else:
                self.status_msg = f"Player {win + 1} ({self.agent_labels[win]}) wins!"

    def _handle_human_key(self, key: int) -> bool:
        p0_keys = {
            pygame.K_w: Action.MOVE_UP,
            pygame.K_s: Action.MOVE_DOWN,
            pygame.K_a: Action.MOVE_LEFT,
            pygame.K_d: Action.MOVE_RIGHT,
            pygame.K_f: Action.FIRE,
            pygame.K_x: Action.STAY,
        }
        p1_keys = {
            pygame.K_UP: Action.MOVE_UP,
            pygame.K_DOWN: Action.MOVE_DOWN,
            pygame.K_LEFT: Action.MOVE_LEFT,
            pygame.K_RIGHT: Action.MOVE_RIGHT,
            pygame.K_RSHIFT: Action.FIRE,
            pygame.K_RETURN: Action.STAY,
        }

        if self.agents[0] is None and self.agents[1] is not None:
            combined = {**p0_keys, **p1_keys, pygame.K_SPACE: Action.FIRE}
            if key in combined:
                self.pending_human[0] = combined[key]
                self.step_once()
                return True
        elif self.agents[1] is None and self.agents[0] is not None:
            combined = {**p0_keys, **p1_keys, pygame.K_SPACE: Action.FIRE}
            if key in combined:
                self.pending_human[1] = combined[key]
                self.step_once()
                return True
        elif self.agents[0] is None and self.agents[1] is None:
            if key in p0_keys:
                self.pending_human[0] = p0_keys[key]
            elif key in p1_keys:
                self.pending_human[1] = p1_keys[key]
            else:
                return False
            if self.pending_human[0] is not None and self.pending_human[1] is not None:
                self.step_once()
            return True
        return False

    def handle_event(self, event) -> bool:
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.MOUSEWHEEL:
            self.scroll_logs(event.y)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for btn in self.buttons:
                if btn.hit(event.pos):
                    btn.action()
                    break
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return False
            if event.key == pygame.K_PAGEUP:
                self.scroll_logs(LOG_VISIBLE)
                return True
            if event.key == pygame.K_PAGEDOWN:
                self.scroll_logs(-LOG_VISIBLE)
                return True
            if self._handle_human_key(event.key):
                return True
            if event.key == pygame.K_SPACE:
                self.toggle_play()
            elif event.key == pygame.K_n:
                self.step_once()
            elif event.key == pygame.K_r:
                self.reset_match()
            elif event.key == pygame.K_m:
                self.next_map()
            elif event.key == pygame.K_EQUALS or event.key == pygame.K_PLUS:
                self.change_speed(1)
            elif event.key == pygame.K_MINUS:
                self.change_speed(-1)
        return True

    def update(self, dt: float) -> None:
        if not self.playing or self.state.is_terminal():
            return
        self.timer += dt
        interval = 1.0 / SPEEDS[self.speed_idx]
        if self.timer >= interval:
            self.timer = 0.0
            self.step_once()

    def _draw_text(self, text: str, pos, font="ui", color=TEXT) -> None:
        self.screen.blit(self.fonts[font].render(text, True, color), pos)

    def _draw_bar(self, rect: pygame.Rect, val: int, max_val: int, color) -> None:
        pygame.draw.rect(self.screen, (20, 22, 28), rect, border_radius=3)
        ratio = max(0.0, min(1.0, val / max(1, max_val)))
        fill = pygame.Rect(rect.x, rect.y, int(rect.w * ratio), rect.h)
        if fill.w > 0:
            pygame.draw.rect(self.screen, color, fill, border_radius=3)
        pygame.draw.rect(self.screen, BORDER, rect, 1, border_radius=3)

    def _draw_player_card(self, pid: int, y: int) -> None:
        card = pygame.Rect(PANEL_X, y, 424, 126)
        pygame.draw.rect(self.screen, PANEL_CARD, card, border_radius=6)
        accent = P0_COLOR if pid == 0 else P1_COLOR
        pygame.draw.rect(self.screen, accent, card, 1, border_radius=6)

        tank = self.state.tanks[pid]
        base = self.state.bases[pid]
        tag = f"Player {pid + 1} ({'Blue' if pid == 0 else 'Red'}): {self.agent_labels[pid]}"
        self._draw_text(tag[:46], (card.x + 10, card.y + 8), "bold", accent)

        self._draw_text(
            f"Tank HP: {tank.hp}/{GameState.TANK_INITIAL_HP}",
            (card.x + 10, card.y + 32),
        )
        self._draw_bar(
            pygame.Rect(card.x + 105, card.y + 34, 95, 12),
            tank.hp,
            GameState.TANK_INITIAL_HP,
            accent,
        )

        self._draw_text(
            f"Base HP: {base.hp}/{GameState.BASE_INITIAL_HP}",
            (card.x + 215, card.y + 32),
        )
        self._draw_bar(
            pygame.Rect(card.x + 312, card.y + 34, 100, 12),
            base.hp,
            GameState.BASE_INITIAL_HP,
            accent,
        )

        self._draw_text(
            f"Last Action: {self.last_actions[pid]:<10}  Pos: ({tank.x},{tank.y}) {tank.facing.name}",
            (card.x + 10, card.y + 58),
            "ui",
            TEXT,
        )

        agent = self.agents[pid]
        if agent is not None:
            m = agent.last_metrics
            self._draw_text(
                f"Nodes: {m.nodes_explored} | Depth: {m.depth_reached} | Cutoffs: {m.cutoffs} | TT: {m.tt_hits}",
                (card.x + 10, card.y + 80),
                "ui",
                MUTED,
            )
            self._draw_text(
                f"Time: {m.elapsed_ms:.2f} ms | Eval: {m.best_value:.1f}",
                (card.x + 10, card.y + 100),
                "ui",
                MUTED,
            )
        else:
            hint = "WASD/Arrows: Move | F/Space: Fire | X/Enter: Stay"
            self._draw_text(hint, (card.x + 10, card.y + 84), "ui", MUTED)

    def draw_panel(self) -> None:
        self._draw_text("Tank Battle Arena", (BOARD_X, 18), "title")
        map_name = self.maps[self.map_idx].name
        self._draw_text(
            f"Map: {map_name} ({self.state.width}x{self.state.height})",
            (BOARD_X + 210, 24),
            "ui",
            MUTED,
        )

        for btn in self.buttons:
            active = btn.label == "Play/Pause" and self.playing
            btn.draw(self.screen, self.fonts["ui"], active)

        y = 138
        if self.state.is_terminal():
            w = self.state.winner()
            state_txt = "DRAW" if w is None else f"WINNER: PLAYER {w + 1}"
            state_col = (120, 235, 145)
        else:
            state_txt = "RUNNING" if self.playing else "PAUSED"
            state_col = (245, 215, 110)

        self._draw_text(
            f"Cycle: {self.state.cycle}/{self.state.max_cycles}  |  Speed: {SPEEDS[self.speed_idx]} cyc/s  |  {state_txt}",
            (PANEL_X, y),
            "bold",
            state_col,
        )
        if self.status_msg:
            self._draw_text(self.status_msg[:54], (PANEL_X, y + 22), "ui", MUTED)

        self._draw_player_card(0, 186)
        self._draw_player_card(1, 322)

        log_y = 462
        total = len(self.logs)
        max_scroll = max(0, total - LOG_VISIBLE)
        self.log_scroll = min(self.log_scroll, max_scroll)
        end = total - self.log_scroll
        start = max(0, end - LOG_VISIBLE)
        visible = self.logs[start:end]

        header = "Cycle History"
        if total > 0:
            header += f" ({start + 1}-{end} / {total})"
        self._draw_text(header, (PANEL_X, log_y), "bold")

        log_box = pygame.Rect(PANEL_X, log_y + 22, 424, 186)
        pygame.draw.rect(self.screen, PANEL_CARD, log_box, border_radius=6)
        pygame.draw.rect(self.screen, BORDER, log_box, 1, border_radius=6)
        for i, line in enumerate(visible):
            col = TEXT if (start + i) == total - 1 else MUTED
            self._draw_text(line, (log_box.x + 10, log_box.y + 8 + i * 21), "ui", col)

        if total > LOG_VISIBLE:
            track = pygame.Rect(log_box.right - 10, log_box.y + 8, 5, log_box.h - 16)
            pygame.draw.rect(self.screen, (22, 25, 32), track, border_radius=3)
            thumb_h = max(20, int(track.h * (LOG_VISIBLE / total)))
            pos_ratio = 1.0 - (self.log_scroll / max_scroll)
            thumb_y = track.y + int((track.h - thumb_h) * pos_ratio)
            pygame.draw.rect(
                self.screen,
                (110, 122, 145),
                (track.x, thumb_y, track.w, thumb_h),
                border_radius=3,
            )

        self._draw_text(
            "Keys: Space play/pause, N step, R reset, M map, +/- speed, Wheel/PgUp/PgDn log, Esc quit",
            (BOARD_X, WIN_H - 30),
            "ui",
            MUTED,
        )

    def draw(self) -> None:
        self.screen.fill(BG)
        self.renderer.draw(self.screen, self.state)
        self.draw_panel()
        pygame.display.flip()

    def run(self) -> None:
        running = True
        while running:
            dt = self.clock.tick(60) / 1000.0
            for event in pygame.event.get():
                if not self.handle_event(event):
                    running = False
                    break
            self.update(dt)
            self.draw()
        pygame.quit()


def parse_args():
    parser = argparse.ArgumentParser(description="Tank Battle PyGame Arena")
    parser.add_argument("--map", type=str, default=None, help="Path to map .txt file")
    parser.add_argument(
        "--p0-ext", type=str, default=None, help="External .py agent for Player 1"
    )
    parser.add_argument(
        "--p1-ext", type=str, default=None, help="External .py agent for Player 2"
    )
    parser.add_argument(
        "--p0", type=int, default=0, help="Built-in agent index for Player 1 (0-6)"
    )
    parser.add_argument(
        "--p1", type=int, default=4, help="Built-in agent index for Player 2 (0-6)"
    )
    parser.add_argument(
        "--autoplay", action="store_true", help="Start match immediately"
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    app = TankBattleApp(
        map_path=args.map,
        p0_ext=args.p0_ext,
        p1_ext=args.p1_ext,
        p0_idx=args.p0,
        p1_idx=args.p1,
        autoplay=args.autoplay,
    )
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
