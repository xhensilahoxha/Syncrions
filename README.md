# ⬡ Syncrion

**Industrial Production Scheduling and Optimization**

Syncrion is a Python application that plans how jobs move through machines in a simulated factory. Each job has operations that must happen in a particular order, and different machines may be able to perform the same operation in different amounts of time.

As the number of jobs grows, arranging everything by hand becomes difficult. Syncrion generates schedules automatically, compares a simple scheduling approach with mathematical optimization, and shows what happens when a machine stops working.

## Get started

You will need **Python**, **Git**, and a terminal. **VS Code** is recommended, but optional. This guide uses Windows PowerShell.

| Install | Where to get it | Why you need it |
|---|---|---|
| Python 3 | [python.org/downloads](https://www.python.org/downloads/) | Runs the application |
| Git | [git-scm.com/downloads](https://git-scm.com/downloads) | Downloads the project |
| VS Code (optional) | [code.visualstudio.com](https://code.visualstudio.com/) | Makes editing and running the code easier |

**1. Download the project.** The GitHub repository is currently private, so you must have access to it and sign in when prompted.

```powershell
git clone https://github.com/xhensilahoxha/Syncrions.git
cd Syncrions
```

**2. Create a virtual environment and install the project.** Run these commands in the project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

If PowerShell blocks activation, you can run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned` and try the activation command again. This only changes the policy for the current PowerShell session.

**3. Start the dashboard.**

```powershell
python -m streamlit run app/dashboard.py
```

Streamlit will show a local address (usually `http://localhost:8501`). Open it in your browser if it does not open automatically. Press **Ctrl+C** in the terminal to stop the app.

> The installation command relies on the dependencies declared in `pyproject.toml`. If Streamlit or another package is reported missing, check that file and install the missing dependency before rerunning the command.

## How the scheduling problem works

A **job** is an order, and an **operation** is one step required to complete that order. A **machine** performs an operation. Operations must follow the correct sequence, and a machine cannot process two operations simultaneously.

```mermaid
flowchart LR
    A[Job 1] --> B[Operation 1]
    B --> C[Operation 2]
    C --> D[Operation 3]
    E[Machine options] --> B
    E --> C
    E --> D
```

The application uses a **random seed** to generate reproducible scenarios. With the same number of machines, jobs, and seed, you can compare scheduling methods on the same production problem.

## What you can do in the dashboard

| Section | What it does |
|---|---|
| **Production Scheduling** | Creates a schedule and shows when each operation runs on each machine. |
| **Compare Objectives** | Compares Greedy scheduling with two CP-SAT optimization objectives. |
| **Disruption & Recovery** | Simulates machine downtime or failure and shows the revised schedule. |

### Scheduling methods and objectives

**Greedy** creates a schedule by making decisions step by step. It is fast, but it does not guarantee the best result. **CP-SAT**, from Google OR-Tools, searches mathematically for good schedules while respecting production constraints.

| CP-SAT objective | What it prioritizes |
|---|---|
| **Makespan** | Finishing the entire production schedule as early as possible. |
| **Deadline-aware** | Reducing delivery delays first, then reducing the overall completion time. |

A schedule can finish earlier overall and still make one or more orders late. This is why Syncrion lets you compare both objectives.

### When a machine becomes unavailable

```mermaid
flowchart TD
    A[Machine unavailable] --> B[Planned downtime]
    A --> C[Dynamic rescheduling]
    A --> D[Failure during operation]
    B --> E[Plan around known downtime]
    C --> F[Keep completed or ongoing work where applicable and replan the rest]
    D --> G[Account for lost partial work and restart interrupted operations]
```

The revised schedule is shown alongside the original. Operations already completed or otherwise fixed are preserved; other operations can be reassigned or moved to different times.

### Reading the results

| Measure | Meaning |
|---|---|
| **Makespan** | When the last operation finishes. |
| **Total tardiness** | Total amount of time jobs finish after their due dates. |
| **Late jobs** | Number of jobs completed after their deadlines. |
| **Machine utilization** | How much of the available schedule time machines are working. |
| **Solve time** | How long the algorithm took to compute a schedule. |

The **Gantt chart** shows operations on machine timelines. The deadline table shows each job's due date, completion time, and delay.

## How the code is organized

```text
Syncrions/
├── app/dashboard.py            # Streamlit interface
├── src/optiflow/
│   ├── models.py               # Jobs, operations, and machines
│   ├── simulator.py            # Synthetic production scenarios
│   ├── scheduler.py            # Greedy scheduling
│   ├── optimizer.py            # CP-SAT optimization
│   ├── rescheduling.py         # Machine disruption recovery
│   └── metrics.py              # Schedule validation and metrics
├── benchmarks/benchmark_suite.py
├── tests/                      # Automated correctness tests
├── run_experiment.py
└── pyproject.toml
```

The internal Python package is still named `optiflow`; **Syncrion** is the application and repository name. This does not affect how the application runs.

```mermaid
flowchart LR
    A[Generate scenario] --> B[Greedy and CP-SAT]
    B --> C[Validate and measure]
    C --> D[Display schedules]
    D --> E[Optional disruption]
    E --> F[Replan and compare]
```

## Experiments and tests

The **benchmarks** compare the scheduling methods on several reproducible scenarios. The project uses three machine/job configurations with three random seeds each, giving **nine scenarios**. Results can be compared using makespan, tardiness, utilization, and computation time. These experiments help explain the trade-offs between methods; they do not establish that one algorithm is best for every factory.

The **pytest tests** serve a different purpose: they check whether scenario generation, machine constraints, operation order, optimization, and rescheduling behave as expected.

Run them separately from the project folder:

```powershell
python -m pytest -v
python benchmarks/benchmark_suite.py
```

You can also run a simple experiment with:

```powershell
python run_experiment.py
```

## Technologies and scope

Syncrion uses **Python**, **Google OR-Tools**, **Streamlit**, **Plotly**, **pandas**, and **pytest**. It is a learning and portfolio project built around **simulated production data**. It demonstrates scheduling and recovery methods rather than controlling a real factory. Using it in production would require real manufacturing data, additional constraints, and broader validation.

ng bei der Produktionsplanung unterstützen kann. Für einen Einsatz in einer realen Fabrik wären zusätzliche Datenanbindungen, betriebliche Randbedingungen und eine umfassende Validierung erforderlich.
