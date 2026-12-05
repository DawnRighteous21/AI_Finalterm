# AI Final Project - Introduction to Artificial Intelligence (503043)

Ton Duc Thang University, Faculty of Information Technology.

- Task 1: N-Queens with Propositional Logic (PySAT Glucose3) and Local Search (Min-Conflicts)
- Task 2: Tank Battle with Adversarial Search (Minimax, Alpha-Beta, Heuristic Minimax) and a PyGame arena
- Task 3: Kakuro as a Constraint Satisfaction Problem (constraint propagation + Backtracking Search) with a PyGame visualizer

## Requirements

- **Python 3.10 or newer.** The default Python on macOS 13 (Ventura) is 3.9, which is too old.
  Check with `python3 --version`; if needed, install Python 3.10+ from python.org or with Homebrew (`brew install python@3.12`).
- Packages: `python-sat` and `pygame` (listed in `requirements.txt`).

## Setup

All commands are run from the project root (the folder that contains `source/`).

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Folder Structure

```
source/
  task1/
    nqueens_cnf.py               # Req 1: CNF encoding of N-Queens
    nqueens_pysat.py             # Req 2: Glucose3 solver and experiments
    nqueens_min_conflicts.py     # Req 3: Min-Conflicts and proposed heuristic
  task2/
    engine/                      # Game engine (GameState, rules)
    agents/                      # The four adversarial search agents
    experiments/benchmark.py     # Req 2: benchmarks and demo match
    maps/                        # Map files
    agent_loader.py              # Loads external bots from .py files
    tank_gui.py                  # Req 3: PyGame GUI
    sample_external_bot.py       # Example external bot
  task3/
    kakuro_board.py              # Kakuro board model
    kakuro_solver.py             # Req 2: CSP solver and benchmarks
    kakuro_ui.py                 # Req 3: PyGame visualizer
```

## How to Run

Run every command from the project root with the virtual environment activated.

### Task 1 - N-Queens

| Requirement | Command |
| --- | --- |
| Req 1: CNF encoding | `python source/task1/nqueens_cnf.py` |
| Req 2: Glucose3 experiments | `python source/task1/nqueens_pysat.py` |
| Req 3: Min-Conflicts experiments | `python source/task1/nqueens_min_conflicts.py` |

### Task 2 - Tank Battle

| Requirement | Command |
| --- | --- |
| Req 2: benchmarks and demo match | `python -m source.task2.experiments.benchmark` |
| Req 3: PyGame GUI | `python source/task2/tank_gui.py` |
| Req 3: load an external bot | `python source/task2/tank_gui.py --p1-ext source/task2/sample_external_bot.py --autoplay` |

External bots can also be loaded inside the window with the "Load P1/P2 External .py" buttons.

### Task 3 - Kakuro

| Requirement | Command |
| --- | --- |
| Req 2: solver benchmarks | `python source/task3/kakuro_solver.py` |
| Req 3: PyGame visualizer | `python source/task3/kakuro_ui.py` |
