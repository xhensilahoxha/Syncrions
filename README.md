
# ⬡ Syncrion | Intelligent Production Scheduling & Automation

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat&logo=python&logoColor=white)
![Optimization](https://img.shields.io/badge/Optimization-CP--SAT-7057C2?style=flat)
![OR-Tools](https://img.shields.io/badge/Google-OR--Tools-4285F4?style=flat)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat&logo=streamlit&logoColor=white)
![Pytest](https://img.shields.io/badge/Testing-Pytest-0A9EDC?style=flat&logo=pytest&logoColor=white)

## Overview

Syncrion is a Python application that automates production planning and scheduling in a simulated industrial environment. It determines which machines should process each operation, in what order and at what time, while considering machine availability, operation dependencies and delivery deadlines.

The project compares heuristic scheduling with mathematical optimization and explores how a production plan can be adapted when a machine becomes unavailable. An interactive dashboard allows users to generate production scenarios, compare scheduling strategies and investigate the impact of disruptions.

The focus is on automated decision-making, constraint-based optimization, dynamic rescheduling and the evaluation of automated processes.

## Key Features

- Automatic generation of reproducible production scenarios.
- Automated task allocation and scheduling using Greedy and CP-SAT methods.
- Optimization based on production completion time or delivery delays.
- Dynamic rescheduling in response to machine failures and interruptions.
- Automatic validation of production constraints and calculation of performance metrics.
- Benchmarking of scheduling methods across different production scenarios.
- Interactive Gantt charts, performance comparisons and CSV exports.
- Automated correctness tests for scheduling, optimization and recovery.

## How It Works

```mermaid
flowchart TD
    A[Jobs, machines and deadlines] --> B[Production scenario]
    B --> C[Greedy scheduling]
    B --> D[CP-SAT optimization]
    C --> E[Generated schedules]
    D --> E
    E --> F[Validation and performance evaluation]
    F --> G[Dashboard and schedule comparison]
    D --> H[Simulated machine disruption]
    H --> I[Dynamic rescheduling]
    I --> J[Validate revised schedule]
    J --> G
```

A production scenario consists of jobs, each containing a sequence of operations. An operation can be assigned only to an eligible machine, and its processing time may vary depending on the machine selected.

The scheduling methods must ensure that operations follow the required sequence, machines do not process overlapping tasks, and scheduled work respects periods of machine unavailability.

## Scheduling and Optimization

The application implements three scheduling approaches:

| Method | Objective |
| --- | --- |
| **Greedy** | Build a feasible schedule through step-by-step decisions. Provides a fast baseline without guaranteeing optimality. |
| **CP-SAT — Makespan** | Minimize the time at which the last operation finishes. |
| **CP-SAT — Deadline-aware** | Minimize total delivery delays first, then minimize makespan while preserving the optimal tardiness value, when the solver proves that value and sufficient time remains. |

CP-SAT is implemented using Google OR-Tools. Optimization runs are subject to a configurable time limit, so a feasible solution is not necessarily a proven optimal solution.

The same generated production scenario is used for comparing the methods, allowing their performance to be evaluated under identical conditions.

## Disruption and Recovery

Syncrion allows users to simulate changes in machine availability and calculate a revised production schedule.

| Scenario | Recovery behavior |
| --- | --- |
| **Planned downtime** | Generate a schedule that accounts for a known period of machine unavailability. |
| **Machine failure while idle** | Preserve work already started and replan the remaining operations. |
| **Machine failure during an operation** | Record lost processing time, restart the interrupted operation after the failure event when an eligible machine is available, and replan remaining work while preserving unaffected operations already started. |

During dynamic recovery, the application updates machine availability, identifies interrupted operations and fixes the operations that must remain unchanged. The optimization model then generates a new schedule, which is validated against the updated production constraints.

The disruption is initiated by the user in the simulation. The system automates the subsequent planning and recovery calculations; it does not monitor or control physical machinery.

## Performance Evaluation

| Metric | Description |
| --- | --- |
| Makespan | Completion time of the final operation. |
| Total tardiness | Sum of all job completion delays beyond their due dates. |
| Late jobs | Number of jobs completed after their deadlines. |
| Machine utilization | Machine processing time as a percentage of the overall schedule duration. |
| Solve time | Time required to generate a schedule. |
| Lost processing time | Work lost when an operation is interrupted by a simulated machine failure. |

The dashboard visualizes production schedules using Gantt charts and provides job-level deadline information, comparisons between scheduling methods and before/after disruption views. Selected results can be exported as CSV files.

## Getting Started

### Requirements

- Python 3.11 or newer
- Git

### Installation

```bash
git clone https://github.com/xhensilahoxha/Syncrion-Intelligent-Production-Scheduling-and-Automation.git
cd Syncrion-Intelligent-Production-Scheduling-and-Automation
python -m venv .venv
```

Activate the virtual environment:

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS**

```bash
source .venv/bin/activate
```

Install the application and testing dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

### Run the dashboard

```bash
python -m streamlit run app/dashboard.py
```

Open the local address displayed in the terminal (usually `http://localhost:8501`).

Choose the number of machines and jobs, a random seed and a solver time limit, then generate a scenario.

The dashboard provides three sections:

- Production Scheduling
- Comparison of Scheduling Methods
- Disruption and Recovery

The dashboard interface in the supplied version is in German.

## Automated Testing and Benchmarking

### Run the tests

```bash
python -m pytest -v
```

The test suite covers production scenario generation, data models, scheduling constraints, optimization objectives, performance metrics, machine downtime and dynamic rescheduling.

Schedule validation checks eligible machine assignments, operation duration, completeness, operation order, machine capacity and downtime constraints.

### Run the benchmarks

```bash
python benchmarks/benchmark_suite.py
```

The benchmark suite compares Greedy scheduling and both CP-SAT objectives using nine reproducible scenarios: three machine/job configurations (3/5, 5/10 and 5/15) with three random seeds each (42, 123 and 2026).

It also evaluates machine-failure recovery where a suitable schedule and operation are available.

Results are written to CSV files in `benchmarks/`, including algorithm comparisons, summary metrics and disruption recovery results when available.

To run a smaller example comparison:

```bash
python run_experiment.py
```

## Project Structure

```text
.
├── app/
│   └── dashboard.py          # Interactive Streamlit dashboard
├── src/
│   └── optiflow/
│       ├── models.py         # Production data models
│       ├── simulator.py      # Reproducible scenario generation
│       ├── scheduler.py      # Greedy scheduling
│       ├── optimizer.py      # CP-SAT optimization
│       ├── rescheduling.py   # Disruption recovery and replanning
│       └── metrics.py        # Schedule validation and evaluation
├── benchmarks/
│   └── benchmark_suite.py    # Comparative experiments
├── tests/                    # Automated correctness tests
├── run_experiment.py         # Example scheduling comparison
├── pyproject.toml            # Dependencies and package configuration
└── README.md
```

The internal Python package is named `optiflow`; Syncrion is the application name.

## Technologies

| Area | Technologies and methods |
| --- | --- |
| Programming | Python |
| Optimization | Google OR-Tools, CP-SAT, Greedy scheduling |
| Data processing | pandas, NumPy |
| Visualization | Streamlit, Plotly |
| Testing | pytest |
| Evaluation | Scenario simulation, benchmarking, constraint validation |

## Project Scope

Syncrion is a portfolio project built using synthetic production data. It demonstrates automated planning, optimization and recovery in a simulated environment.

A real industrial deployment would require integration with manufacturing systems, operational data, additional production constraints and further validation.
