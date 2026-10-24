from pathlib import Path
from time import perf_counter

import pandas as pd

from optiflow.simulator import generate_scenario
from optiflow.scheduler import greedy_schedule
from optiflow.optimizer import optimize_schedule
from optiflow.metrics import (
    calculate_metrics,
    validate_schedule,
)
from optiflow.rescheduling import reschedule_after_failure

OUTPUT_DIR = Path(__file__).resolve().parent

CONFIGURATIONS = [
    (3, 5),
    (5, 10),
    (5, 15),
]

SEEDS = [42, 123, 2026]

SOLVER_TIME_LIMIT = 10.0

ALGORITHMS = [
    "Greedy",
    "CP-SAT Makespan",
    "CP-SAT Deadline-Aware",
]

# HELPER FUNCTIONS

def run_greedy(scenario):
    """Generate and evaluate a greedy schedule."""

    start = perf_counter()

    schedule = greedy_schedule(scenario)

    runtime = perf_counter() - start

    validate_schedule(scenario, schedule)

    return {
        "schedule": schedule,
        "runtime": runtime,
        "status": "HEURISTIC",
    }


def run_cp_sat(scenario, objective):
    """Optimize a scenario using the selected objective."""

    try:
        result = optimize_schedule(
            scenario,
            time_limit=SOLVER_TIME_LIMIT,
            objective=objective,
        )

        validate_schedule(
            scenario,
            result.schedule,
        )

        return {
            "schedule": result.schedule,
            "runtime": result.solve_time,
            "status": result.status,
            "primary_status": result.primary_status,
            "secondary_status": result.secondary_status,
        }

    except RuntimeError as error:
        print(
            f"CP-SAT ({objective}) unavailable: {error}"
        )

        return {
            "schedule": None,
            "runtime": None,
            "status": "NO_SOLUTION",
            "primary_status": None,
            "secondary_status": None,
        }


def create_result_row(
    machines,
    jobs,
    seed,
    algorithm,
    scenario,
    result,
):
    """Convert an algorithm result into a benchmark row."""

    row = {
        "machines": machines,
        "jobs": jobs,
        "seed": seed,
        "algorithm": algorithm,
        "makespan": None,
        "total_tardiness": None,
        "late_jobs": None,
        "average_utilization": None,
        "runtime_seconds": result["runtime"],
        "status": result["status"],
        "primary_status": result.get(
            "primary_status"
        ),
        "secondary_status": result.get(
            "secondary_status"
        ),
    }

    if result["schedule"] is None:
        return row

    metrics = calculate_metrics(
        scenario,
        result["schedule"],
    )

    row.update({
        "makespan": metrics["makespan"],
        "total_tardiness": metrics["total_tardiness"],
        "late_jobs": metrics["late_jobs"],
        "average_utilization": metrics[
            "average_utilization"
        ],
    })

    return row


# BENCHMARK ONE SCENARIO
def benchmark_scenario(machines, jobs, seed):
    """
    Run Greedy and two CP-SAT objectives on
    exactly the same production scenario.
    """

    scenario = generate_scenario(
        num_machines=machines,
        num_jobs=jobs,
        seed=seed,
    )

    results = {
        "Greedy": run_greedy(scenario),

        "CP-SAT Makespan": run_cp_sat(
            scenario,
            objective="makespan",
        ),

        "CP-SAT Deadline-Aware": run_cp_sat(
            scenario,
            objective="deadline",
        ),
    }

    rows = []

    for algorithm, result in results.items():
        rows.append(
            create_result_row(
                machines,
                jobs,
                seed,
                algorithm,
                scenario,
                result,
            )
        )

    # Machine failure recovery uses the original makespan-optimized schedule.

    recovery_row = None

    cp_schedule = results[
        "CP-SAT Makespan"
    ]["schedule"]

    if cp_schedule is not None:

        candidates = [
            op
            for op in cp_schedule
            if op.end - op.start >= 2
        ]

        if candidates:

            target = min(
                candidates,
                key=lambda op: (
                    op.start,
                    op.machine_id,
                    op.job_id,
                    op.operation_id,
                ),
            )

            failure_time = (
                target.start
                + (target.end - target.start) // 2
            )

            try:
                recovery = reschedule_after_failure(
                    scenario=scenario,
                    original_schedule=cp_schedule,
                    machine_id=target.machine_id,
                    failure_time=failure_time,
                    repair_duration=10,
                    time_limit=SOLVER_TIME_LIMIT,
                    interruption_policy="restart",
                    objective="makespan",
                )

                original_metrics = calculate_metrics(
                    scenario,
                    cp_schedule,
                )

                recovered_metrics = calculate_metrics(
                    recovery.scenario,
                    recovery.updated_schedule,
                )

                recovery_row = {
                    "machines": machines,
                    "jobs": jobs,
                    "seed": seed,
                    "failed_machine": target.machine_id,
                    "failure_time": failure_time,
                    "repair_duration": 10,
                    "original_makespan": (
                        original_metrics["makespan"]
                    ),
                    "recovered_makespan": (
                        recovered_metrics["makespan"]
                    ),
                    "makespan_change": (
                        recovered_metrics["makespan"]
                        - original_metrics["makespan"]
                    ),
                    "original_tardiness": (
                        original_metrics["total_tardiness"]
                    ),
                    "recovered_tardiness": (
                        recovered_metrics["total_tardiness"]
                    ),
                    "lost_processing_time": (
                        recovery.lost_processing_time
                    ),
                    "frozen_operations": len(
                        recovery.frozen_operations
                    ),
                    "replanned_operations": (
                        recovery.affected_operations
                    ),
                    "recovery_status": (
                        recovery.solver_status
                    ),
                    "recovery_runtime_seconds": (
                        recovery.solve_time
                    ),
                }

            except (RuntimeError, ValueError) as error:
                print(
                    f"Recovery unavailable: {error}"
                )

    return rows, recovery_row


# BENCHMARK ANALYSIS

def print_algorithm_summary(df):
    """Display statistics for all three methods."""

    print("\n" + "=" * 65)
    print("ALGORITHM BENCHMARK SUMMARY")
    print("=" * 65)

    summary = (
        df.groupby("algorithm")
        .agg(
            successful_runs=("makespan", "count"),
            mean_makespan=("makespan", "mean"),
            median_makespan=("makespan", "median"),
            std_makespan=("makespan", "std"),
            mean_tardiness=("total_tardiness", "mean"),
            mean_late_jobs=("late_jobs", "mean"),
            mean_runtime=("runtime_seconds", "mean"),
        )
        .reindex(ALGORITHMS)
        .round(3)
    )

    print(summary.to_string())

    return summary


def print_objective_comparison(df):
    """Compare methods using paired scenarios."""

    print("\n" + "=" * 65)
    print("PAIRED OBJECTIVE COMPARISON")
    print("=" * 65)

    pivot = df.pivot_table(
        index=["machines", "jobs", "seed"],
        columns="algorithm",
        values=[
            "makespan",
            "total_tardiness",
            "late_jobs",
        ],
    )

    for algorithm in [
        "CP-SAT Makespan",
        "CP-SAT Deadline-Aware",
    ]:

        greedy_makespan = pivot[
            ("makespan", "Greedy")
        ]

        optimized_makespan = pivot[
            ("makespan", algorithm)
        ]

        paired = pd.DataFrame({
            "greedy": greedy_makespan,
            "optimized": optimized_makespan,
        }).dropna()

        if paired.empty:
            print(
                f"\n{algorithm}: no paired results."
            )
            continue

        improvement = (
            (paired["greedy"] - paired["optimized"])
            / paired["greedy"]
            * 100
        )

        print(f"\n{algorithm} vs Greedy")

        print(
            f"Paired scenarios: {len(improvement)}"
        )

        print(
            f"Average makespan reduction: "
            f"{improvement.mean():.2f}%"
        )

        print(
            f"Median makespan reduction: "
            f"{improvement.median():.2f}%"
        )

    # Compare the two CP-SAT objectives directly.

    makespan_pair = pd.DataFrame({
        "makespan_objective": pivot[
            ("makespan", "CP-SAT Makespan")
        ],
        "deadline_objective": pivot[
            ("makespan", "CP-SAT Deadline-Aware")
        ],
    }).dropna()

    tardiness_pair = pd.DataFrame({
        "makespan_objective": pivot[
            ("total_tardiness", "CP-SAT Makespan")
        ],
        "deadline_objective": pivot[
            ("total_tardiness", "CP-SAT Deadline-Aware")
        ],
    }).dropna()

    print("\nCP-SAT OBJECTIVE TRADE-OFF")

    if not makespan_pair.empty:
        difference = (
            makespan_pair["deadline_objective"]
            - makespan_pair["makespan_objective"]
        )

        print(
            f"Average makespan difference "
            f"(deadline minus makespan): "
            f"{difference.mean():+.2f}"
        )

    if not tardiness_pair.empty:
        reduction = (
            tardiness_pair["makespan_objective"]
            - tardiness_pair["deadline_objective"]
        )

        print(
            f"Average tardiness reduction "
            f"(makespan minus deadline): "
            f"{reduction.mean():.2f}"
        )


def print_solver_status(df):
    """Show how often each CP-SAT objective proved optimal."""

    print("\n" + "=" * 65)
    print("CP-SAT SOLVER STATUS")
    print("=" * 65)

    cp_rows = df[
        df["algorithm"].isin([
            "CP-SAT Makespan",
            "CP-SAT Deadline-Aware",
        ])
    ]

    print(
        cp_rows.groupby(
            ["algorithm", "status"]
        ).size().to_string()
    )

    print(
        "\nNote: Deadline-aware optimization uses "
        "two stages. An OPTIMAL result means "
        "both optimization priorities were proved."
    )


# MAIN EXPERIMENT

def main():

    all_rows = []
    recovery_rows = []

    total = (
        len(CONFIGURATIONS)
        * len(SEEDS)
    )

    current = 0

    for machines, jobs in CONFIGURATIONS:

        for seed in SEEDS:

            current += 1

            print(
                f"\nExperiment {current}/{total}"
                f" | Machines={machines}"
                f" | Jobs={jobs}"
                f" | Seed={seed}",
                flush=True,
            )

            rows, recovery = benchmark_scenario(
                machines,
                jobs,
                seed,
            )

            all_rows.extend(rows)

            if recovery is not None:
                recovery_rows.append(recovery)

            for row in rows:

                print(
                    f"  {row['algorithm']:<23}"
                    f" Makespan={str(row['makespan']):<6}"
                    f" Tardiness={str(row['total_tardiness']):<6}"
                    f" Status={row['status']}"
                )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    comparison_df = pd.DataFrame(all_rows)

    comparison_df.to_csv(
        OUTPUT_DIR / "algorithm_comparison.csv",
        index=False,
    )

    summary_df = print_algorithm_summary(
        comparison_df
    )

    summary_df.to_csv(
        OUTPUT_DIR / "algorithm_summary.csv"
    )

    print_objective_comparison(
        comparison_df
    )

    print_solver_status(
        comparison_df
    )

    if recovery_rows:

        recovery_df = pd.DataFrame(
            recovery_rows
        )

        recovery_df.to_csv(
            OUTPUT_DIR / "advanced_failure_results.csv",
            index=False,
        )

        print("\n" + "=" * 65)
        print("MACHINE FAILURE RECOVERY SUMMARY")
        print("=" * 65)

        print(
            recovery_df[
                [
                    "makespan_change",
                    "lost_processing_time",
                    "replanned_operations",
                    "recovery_runtime_seconds",
                ]
            ].mean().round(3).to_string()
        )

    print("\nBenchmark completed.")
    print(f"Results saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
