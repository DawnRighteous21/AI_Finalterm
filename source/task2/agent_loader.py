import importlib.util
import inspect
import time
from pathlib import Path
from typing import Callable, Optional

from .agents import (
    AlphaBetaAgent,
    HeuristicAlphaBetaAgent,
    HeuristicMinimaxAgent,
    MinimaxAgent,
    SearchMetrics,
    TankAgent,
)
from .engine import Action, GameState

MAPS_DIR = Path(__file__).resolve().parent / "maps"

ACTION_NAMES = {a.value: a for a in Action}


class ExternalAgentAdapter(TankAgent):
    def __init__(self, target, name: str) -> None:
        super().__init__(name=name)
        self._target = target

    def choose_action(self, state: GameState, player_id: int) -> Action:
        start = time.perf_counter()
        legal = state.legal_actions(player_id)
        try:
            if callable(self._target):
                raw = self._target(state, player_id)
            else:
                raw = self._target.choose_action(state, player_id)
            action = self._normalize(raw, legal)
        except Exception:
            action = Action.STAY

        elapsed_ms = (time.perf_counter() - start) * 1000.0
        target_metrics = getattr(self._target, "last_metrics", None)
        if isinstance(target_metrics, SearchMetrics):
            self.last_metrics = target_metrics
            if self.last_metrics.elapsed_ms <= 0.0:
                self.last_metrics.elapsed_ms = elapsed_ms
        else:
            self.last_metrics = SearchMetrics(elapsed_ms=elapsed_ms)
        return action

    @staticmethod
    def _normalize(raw, legal: list[Action]) -> Action:
        if isinstance(raw, Action):
            return raw if raw in legal else Action.STAY
        if isinstance(raw, str):
            mapped = ACTION_NAMES.get(raw.strip().upper())
            if mapped in legal:
                return mapped
        return Action.STAY


def load_external_agent(
    file_path: str | Path,
    class_name: Optional[str] = None,
) -> TankAgent:
    path = Path(file_path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Agent file not found: {path}")

    mod_name = f"ext_tank_agent_{path.stem}_{abs(hash(str(path)))}"
    spec = importlib.util.spec_from_file_location(mod_name, str(path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load module from {path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    if class_name:
        cls = getattr(module, class_name)
        inst = cls()
        label = getattr(inst, "name", f"Ext:{class_name}")
        return ExternalAgentAdapter(inst, label)

    if hasattr(module, "create_agent") and callable(module.create_agent):
        inst = module.create_agent()
        label = getattr(inst, "name", f"Ext:{path.stem}")
        return ExternalAgentAdapter(inst, label)

    for name, obj in inspect.getmembers(module, inspect.isclass):
        if obj.__module__ != module.__name__:
            continue
        if issubclass(obj, TankAgent) and obj is not TankAgent:
            inst = obj()
            label = getattr(inst, "name", f"Ext:{name}")
            return ExternalAgentAdapter(inst, label)

    for name, obj in inspect.getmembers(module, inspect.isclass):
        if obj.__module__ != module.__name__:
            continue
        if callable(getattr(obj, "choose_action", None)):
            inst = obj()
            label = getattr(inst, "name", f"Ext:{name}")
            return ExternalAgentAdapter(inst, label)

    if hasattr(module, "choose_action") and callable(module.choose_action):
        return ExternalAgentAdapter(module.choose_action, f"Ext:{path.stem}")

    raise ValueError(
        f"No TankAgent subclass, create_agent(), or choose_action() found in {path.name}"
    )


def builtin_agent_specs() -> list[tuple[str, Callable[[], Optional[TankAgent]]]]:
    return [
        (
            "Heuristic AB (ID 100ms)",
            lambda: HeuristicAlphaBetaAgent(
                max_depth=5, time_limit_s=0.10, use_transposition_table=True
            ),
        ),
        (
            "Heuristic AB (d=3, TT)",
            lambda: HeuristicAlphaBetaAgent(max_depth=3, use_transposition_table=True),
        ),
        (
            "Heuristic AB (d=2)",
            lambda: HeuristicAlphaBetaAgent(max_depth=2, use_transposition_table=True),
        ),
        (
            "Heuristic Minimax (d=2)",
            lambda: HeuristicMinimaxAgent(max_depth=2),
        ),
        (
            "Alpha-Beta (d=2)",
            lambda: AlphaBetaAgent(max_depth=2),
        ),
        (
            "Minimax (d=2)",
            lambda: MinimaxAgent(max_depth=2),
        ),
        ("Human (Keyboard)", lambda: None),
    ]


def discover_maps() -> list[Path]:
    paths = sorted(MAPS_DIR.glob("*.txt"))
    priority = {"battle_city_13x13.txt": 0, "skirmish_7x7.txt": 1}
    return sorted(paths, key=lambda p: (priority.get(p.name, 2), p.name))
