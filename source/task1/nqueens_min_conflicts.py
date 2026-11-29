from abc import ABC, abstractmethod
from dataclasses import dataclass
import random
import time


@dataclass(slots=True)
class SolveResult:
    solved: bool
    steps: int
    elapsed_ms: float
    positions: list[tuple[int, int]]


class NQueensBoard:
    def __init__(self, n: int, initial_queens: list[int]) -> None:
        if n < 4:
            raise ValueError("N must be >= 4.")
        if len(initial_queens) != n:
            raise ValueError("Initial assignment length must equal N.")
        self.n = n
        self.queens = list(initial_queens)
        self._diag_offset = n - 1
        self.row_counts = [0] * n
        self.diag1_counts = [0] * (2 * n - 1)
        self.diag2_counts = [0] * (2 * n - 1)
        for col, row in enumerate(self.queens):
            self.row_counts[row] += 1
            self.diag1_counts[row - col + self._diag_offset] += 1
            self.diag2_counts[row + col] += 1
        self.attacking_pairs = self._compute_attacking_pairs()

    def _compute_attacking_pairs(self) -> int:
        pairs = 0
        for count in self.row_counts:
            if count > 1:
                pairs += count * (count - 1) // 2
        for count in self.diag1_counts:
            if count > 1:
                pairs += count * (count - 1) // 2
        for count in self.diag2_counts:
            if count > 1:
                pairs += count * (count - 1) // 2
        return pairs

    def is_solution(self) -> bool:
        return self.attacking_pairs == 0

    def queen_conflicts(self, col: int) -> int:
        row = self.queens[col]
        return (
            (self.row_counts[row] - 1)
            + (self.diag1_counts[row - col + self._diag_offset] - 1)
            + (self.diag2_counts[row + col] - 1)
        )

    def conflicts_at(self, col: int, row: int) -> int:
        if row == self.queens[col]:
            return self.queen_conflicts(col)
        return (
            self.row_counts[row]
            + self.diag1_counts[row - col + self._diag_offset]
            + self.diag2_counts[row + col]
        )

    def move_queen(self, col: int, new_row: int) -> None:
        old_row = self.queens[col]
        if old_row == new_row:
            return
        old_conflicts = self.queen_conflicts(col)
        new_conflicts = self.conflicts_at(col, new_row)
        offset = self._diag_offset
        self.row_counts[old_row] -= 1
        self.diag1_counts[old_row - col + offset] -= 1
        self.diag2_counts[old_row + col] -= 1
        self.row_counts[new_row] += 1
        self.diag1_counts[new_row - col + offset] += 1
        self.diag2_counts[new_row + col] += 1
        self.queens[col] = new_row
        self.attacking_pairs += new_conflicts - old_conflicts

    def to_positions(self) -> list[tuple[int, int]]:
        return [(row, col) for col, row in enumerate(self.queens)]

    @staticmethod
    def is_valid_positions(n: int, positions: list[tuple[int, int]]) -> bool:
        if len(positions) != n:
            return False
        rows = set()
        cols = set()
        diag1 = set()
        diag2 = set()
        for r, c in positions:
            if not (0 <= r < n and 0 <= c < n):
                return False
            d1 = r - c
            d2 = r + c
            if r in rows or c in cols or d1 in diag1 or d2 in diag2:
                return False
            rows.add(r)
            cols.add(c)
            diag1.add(d1)
            diag2.add(d2)
        return True


class VariableSelectionStrategy(ABC):
    def __init__(self, name: str) -> None:
        self.name = name

    def reset(self, n: int) -> None:
        pass

    def on_move(self, col: int, step: int) -> None:
        pass

    @abstractmethod
    def select_variable(
        self,
        board: NQueensBoard,
        step: int,
        rng: random.Random,
    ) -> int:
        raise NotImplementedError


class RandomConflictedStrategy(VariableSelectionStrategy):
    def __init__(self) -> None:
        super().__init__(name="Standard (Random)")

    def select_variable(
        self,
        board: NQueensBoard,
        step: int,
        rng: random.Random,
    ) -> int:
        queens = board.queens
        row_counts = board.row_counts
        diag1 = board.diag1_counts
        diag2 = board.diag2_counts
        offset = board.n - 1
        conflicted = [
            col
            for col in range(board.n)
            if (
                row_counts[queens[col]]
                + diag1[queens[col] - col + offset]
                + diag2[queens[col] + col]
            )
            > 3
        ]
        return rng.choice(conflicted)


class MaxConflictsTabuStrategy(VariableSelectionStrategy):
    def __init__(self, tabu_tenure: int = 3) -> None:
        super().__init__(name=f"Max-Conflicts + Tabu(t={tabu_tenure})")
        self.tabu_tenure = tabu_tenure
        self._last_moved: list[int] = []

    def reset(self, n: int) -> None:
        self._last_moved = [-self.tabu_tenure - 1] * n

    def on_move(self, col: int, step: int) -> None:
        self._last_moved[col] = step

    def select_variable(
        self,
        board: NQueensBoard,
        step: int,
        rng: random.Random,
    ) -> int:
        queens = board.queens
        row_counts = board.row_counts
        diag1 = board.diag1_counts
        diag2 = board.diag2_counts
        offset = board.n - 1
        last_moved = self._last_moved
        tenure = self.tabu_tenure

        best_conf = -1
        best_age = step + 1
        best_cols: list[int] = []

        fallback_age = step + 1
        fallback_conf = -1
        fallback_cols: list[int] = []

        for col in range(board.n):
            row = queens[col]
            conf = (
                row_counts[row]
                + diag1[row - col + offset]
                + diag2[row + col]
                - 3
            )
            if conf <= 0:
                continue
            moved_at = last_moved[col]
            if step - moved_at > tenure:
                if conf > best_conf or (conf == best_conf and moved_at < best_age):
                    best_conf = conf
                    best_age = moved_at
                    best_cols = [col]
                elif conf == best_conf and moved_at == best_age:
                    best_cols.append(col)
            else:
                if moved_at < fallback_age or (
                    moved_at == fallback_age and conf > fallback_conf
                ):
                    fallback_age = moved_at
                    fallback_conf = conf
                    fallback_cols = [col]
                elif moved_at == fallback_age and conf == fallback_conf:
                    fallback_cols.append(col)

        candidates = best_cols if best_cols else fallback_cols
        return candidates[0] if len(candidates) == 1 else rng.choice(candidates)


class MinConflictsSolver:
    def __init__(self, strategy: VariableSelectionStrategy) -> None:
        self.strategy = strategy

    def solve(
        self,
        n: int,
        max_steps: int,
        initial_queens: list[int],
        seed: int,
    ) -> SolveResult:
        rng = random.Random(seed)
        board = NQueensBoard(n, initial_queens)
        self.strategy.reset(n)

        start = time.perf_counter()
        for step in range(1, max_steps + 1):
            if board.is_solution():
                elapsed_ms = (time.perf_counter() - start) * 1000.0
                return SolveResult(True, step - 1, elapsed_ms, board.to_positions())
            col = self.strategy.select_variable(board, step, rng)
            new_row = self._select_min_conflict_row(board, col, rng)
            board.move_queen(col, new_row)
            self.strategy.on_move(col, step)

        solved = board.is_solution()
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return SolveResult(
            solved,
            max_steps,
            elapsed_ms,
            board.to_positions() if solved else [],
        )

    @staticmethod
    def _select_min_conflict_row(
        board: NQueensBoard,
        col: int,
        rng: random.Random,
    ) -> int:
        n = board.n
        cur_row = board.queens[col]
        row_counts = board.row_counts
        diag1 = board.diag1_counts
        diag2 = board.diag2_counts
        offset = n - 1 - col

        min_conf = 3 * n
        best_rows: list[int] = []
        for row in range(n):
            conf = row_counts[row] + diag1[row + offset] + diag2[row + col]
            if row == cur_row:
                conf -= 3
            if conf < min_conf:
                min_conf = conf
                best_rows = [row]
            elif conf == min_conf:
                best_rows.append(row)

        if len(best_rows) > 1 and cur_row in best_rows:
            best_rows = [r for r in best_rows if r != cur_row]
        return best_rows[0] if len(best_rows) == 1 else rng.choice(best_rows)


class ExperimentRunner:
    def __init__(
        self,
        sizes: list[int],
        trials: int = 30,
        base_seed: int = 42,
    ) -> None:
        self.sizes = sizes
        self.trials = trials
        self.base_seed = base_seed

    def run(self) -> None:
        std_solver = MinConflictsSolver(RandomConflictedStrategy())
        heur_solver = MinConflictsSolver(MaxConflictsTabuStrategy(tabu_tenure=3))

        print(
            f"{'N':>5} | {'MaxStp':>6} | "
            f"{'Std Succ%':>9} {'Std Steps':>9} {'Std ms':>9} | "
            f"{'Heur Succ%':>10} {'Heur Steps':>10} {'Heur ms':>9} | "
            f"{'Step Red%':>9} {'Speedup':>7}"
        )
        print("-" * 106)

        latex_rows: list[str] = []
        for n in self.sizes:
            max_steps = max(500, 5 * n)
            std_solved = 0
            std_steps_all: list[int] = []
            std_times: list[float] = []

            heur_solved = 0
            heur_steps_all: list[int] = []
            heur_times: list[float] = []

            for trial in range(self.trials):
                init_rng = random.Random(self.base_seed + n * 1000 + trial)
                initial = [init_rng.randrange(n) for _ in range(n)]
                solve_seed = self.base_seed + n * 10_000 + trial

                res_std = std_solver.solve(n, max_steps, initial, solve_seed)
                if res_std.solved:
                    assert NQueensBoard.is_valid_positions(n, res_std.positions)
                    std_solved += 1
                std_steps_all.append(res_std.steps)
                std_times.append(res_std.elapsed_ms)

                res_heur = heur_solver.solve(n, max_steps, initial, solve_seed)
                if res_heur.solved:
                    assert NQueensBoard.is_valid_positions(n, res_heur.positions)
                    heur_solved += 1
                heur_steps_all.append(res_heur.steps)
                heur_times.append(res_heur.elapsed_ms)

            std_rate = 100.0 * std_solved / self.trials
            heur_rate = 100.0 * heur_solved / self.trials
            std_avg_steps = sum(std_steps_all) / self.trials
            heur_avg_steps = sum(heur_steps_all) / self.trials
            std_avg_ms = sum(std_times) / self.trials
            heur_avg_ms = sum(heur_times) / self.trials
            step_red = (
                100.0 * (std_avg_steps - heur_avg_steps) / std_avg_steps
                if std_avg_steps > 0
                else 0.0
            )
            speedup = std_avg_ms / heur_avg_ms if heur_avg_ms > 0 else 0.0

            print(
                f"{n:>5} | {max_steps:>6} | "
                f"{std_rate:>8.1f}% {std_avg_steps:>9.1f} {std_avg_ms:>9.2f} | "
                f"{heur_rate:>9.1f}% {heur_avg_steps:>10.1f} {heur_avg_ms:>9.2f} | "
                f"{step_red:>8.1f}% {speedup:>6.2f}x"
            )
            latex_rows.append(
                f"{n} & {std_rate:.0f}\\% & {std_avg_steps:.1f} & {std_avg_ms:.2f} & "
                f"{heur_rate:.0f}\\% & {heur_avg_steps:.1f} & {heur_avg_ms:.2f} \\\\"
            )

        print("\nLaTeX Table Rows:")
        for row in latex_rows:
            print(row)


if __name__ == "__main__":
    runner = ExperimentRunner(
        sizes=[4, 8, 16, 30, 50, 100, 200, 500],
        trials=30,
        base_seed=42,
    )
    runner.run()
