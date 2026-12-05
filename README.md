# Introduction to Artificial Intelligence (503043) - Final Project

**Ton Duc Thang University** | Faculty of Information Technology | **Group 02**

An object-oriented Python implementation of three classical AI problems with experimental benchmarks and interactive PyGame visualizers:

- **Task 1 (N-Queens):** Propositional Logic CNF encoding (`PySAT` / `Glucose3`) and Local Search (`Min-Conflicts` with a `Max-Conflicts + Tabu` heuristic).
- **Task 2 (Tank Battle):** Adversarial Search (`Minimax`, `Alpha-Beta`, `Heuristic Minimax`, `Heuristic Alpha-Beta + TT + Iterative Deepening`) with a PyGame arena and dynamic external bot loader.
- **Task 3 (Kakuro):** Constraint Satisfaction Problem solver (`Domain Preprocessing`, `MAC` with `AC-3` + `REVISE-RUN`, `MRV`, `Degree`, `LCV`) with a step-by-step PyGame trace visualizer.

---

## Team Members

| Member               | Student ID | Assigned Tasks                 |
| :------------------- | :--------: | :----------------------------- |
| Trần Quang Duy       |  524H0012  | Task 2 (Req 3), Task 3 (Req 2) |
| Lý Tín Hòa           |  524H0015  | Task 1 (Req 3), Task 2 (Req 2) |
| Lý Phúc Hải          |  524H0013  | Task 1 (Req 1), Task 3 (Req 3) |
| Nguyễn Duy Khang     |  524H0017  | Task 1 (Req 2), Task 3 (Req 1) |
| Nguyễn Dương Tấn Đức |  524H0011  | Task 2 (Req 1), Task 4         |

---

## Requirements & Setup

- **Python 3.10 or newer.** _(Note: default Python on macOS 13 Ventura is 3.9, which is unsupported. Check with `python3 --version` and install Python 3.10+ via python.org or `brew install python@3.12` if needed.)_
- **Dependencies:** `python-sat`, `pygame` (listed in `requirements.txt`).

Run all setup and execution commands from the **project root** (the folder containing `source/`).

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## Project Structure

```text
.
├── README.md
├── requirements.txt
├── report.pdf
├── demo.txt
└── source/
    ├── task1/
    │   ├── nqueens_cnf.py               # Req 1: CNF encoder & formula verification
    │   ├── nqueens_pysat.py             # Req 2: Glucose3 solver & runtime experiments
    │   └── nqueens_min_conflicts.py     # Req 3: Standard vs. Max-Conflicts + Tabu
    ├── task2/
    │   ├── engine/                      # GameMap, GameState, Action, entities
    │   ├── agents/                      # Minimax, Alpha-Beta, Heuristic agents
    │   ├── experiments/benchmark.py     # Req 2: Search benchmarks & demo match
    │   ├── maps/                        # battle_city_13x13.txt, skirmish_7x7.txt
    │   ├── agent_loader.py              # Dynamic external .py bot importer
    │   ├── sample_external_bot.py       # Reference standalone external bot
    │   └── tank_gui.py                  # Req 3: Interactive PyGame arena
    └── task3/
        ├── kakuro_board.py              # CSP grid parser & P(k, T) lookup cache
        ├── kakuro_solver.py             # Req 2: MAC/FC/BT solver & ablation benchmarks
        └── kakuro_ui.py                 # Req 3: Interactive PyGame trace visualizer
```

---

## How to Run

### Task 1 - N-Queens (Propositional Logic & Local Search)

| Requirement                               | Command                                        |
| :---------------------------------------- | :--------------------------------------------- |
| Req 1: CNF encoding check                 | `python source/task1/nqueens_cnf.py`           |
| Req 2: Glucose3 experiments (N >= 4)      | `python source/task1/nqueens_pysat.py`         |
| Req 3: Min-Conflicts heuristic comparison | `python source/task1/nqueens_min_conflicts.py` |

### Task 2 - Tank Battle (Adversarial Search & Arena)

| Requirement                      | Command                                                                                   |
| :------------------------------- | :---------------------------------------------------------------------------------------- |
| Req 2: Benchmarks & demo match   | `python -m source.task2.experiments.benchmark`                                            |
| Req 3: Launch PyGame arena       | `python source/task2/tank_gui.py`                                                         |
| Req 3: Load external bot via CLI | `python source/task2/tank_gui.py --p1-ext source/task2/sample_external_bot.py --autoplay` |

Optional CLI flags for `tank_gui.py`: `--map <path>`, `--p0 <0-6>`, `--p1 <0-6>`, `--p0-ext <file.py>`, `--p1-ext <file.py>`, `--autoplay`. External `.py` bots (exposing a `TankAgent` subclass, `create_agent()`, or `choose_action(state, player_id)`) can also be loaded in-window via **Load P1/P2 External .py**.

### Task 3 - Kakuro (Constraint Satisfaction Problem)

| Requirement                              | Command                                |
| :--------------------------------------- | :------------------------------------- |
| Req 2: Solver ablation & stability tests | `python source/task3/kakuro_solver.py` |
| Req 3: Launch PyGame visualizer          | `python source/task3/kakuro_ui.py`     |

---

## UI Controls & Keyboard Shortcuts

### Tank Battle Arena (`source/task2/tank_gui.py`)

| Input                              | Action                                                                           |
| :--------------------------------- | :------------------------------------------------------------------------------- |
| `Space`                            | Play / Pause match _(in 1P Human vs. AI mode, fires weapon)_                     |
| `N`                                | Step forward 1 game cycle                                                        |
| `R`                                | Reset current match                                                              |
| `M`                                | Switch arena map (`battle_city_13x13.txt` / `skirmish_7x7.txt`)                  |
| `+` / `-`                          | Increase / decrease simulation speed (1-15 cycles/s)                             |
| `Mouse Wheel` / `PgUp` / `PgDn`    | Scroll **Cycle History** log                                                     |
| `W A S D` / `F` / `X`              | Human Player 1: Move / Fire / Stay _(Arrow keys + `Space` also work in 1P mode)_ |
| `Arrow Keys` / `R-Shift` / `Enter` | Human Player 2: Move / Fire / Stay                                               |
| `Esc`                              | Quit                                                                             |

_Side-panel buttons also control Play/Pause, Step, Reset, Map, Speed, P1/P2 Agent selection, and External `.py` loading._

### Kakuro CSP Visualizer (`source/task3/kakuro_ui.py`)

| Input            | Action                                                                                        |
| :--------------- | :-------------------------------------------------------------------------------------------- |
| `Space`          | Play / Pause trace replay                                                                     |
| `Right` / `Left` | Step forward / step backward 1 trace step                                                     |
| `Up` / `Down`    | Increase / decrease replay speed (1-400 steps/s)                                              |
| `S`              | Jump directly to the solved state                                                             |
| `R`              | Reset replay to Step 1                                                                        |
| `D`              | Toggle candidate domain mini-grids (`1-9`)                                                    |
| `C`              | Cycle solver configuration (MAC + Heuristics, FC + Heuristics, Fixed MAC, Fixed FC, Plain BT) |
| `B`              | Switch board (`5x5 example` / `9x9 complex`)                                                  |
| `Esc`            | Quit                                                                                          |
