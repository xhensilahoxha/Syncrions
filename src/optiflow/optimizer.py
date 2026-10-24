
from dataclasses import dataclass
from time import perf_counter

from ortools.sat.python import cp_model

from optiflow.models import ProductionScenario
from optiflow.scheduler import ScheduledOperation


@dataclass
class OptimizationResult:
    schedule: list[ScheduledOperation]
    makespan: int
    status: str
    solve_time: float
    objective: str = "makespan"
    total_tardiness: int = 0
    primary_status: str | None = None
    secondary_status: str | None = None


def optimize_schedule(
    scenario: ProductionScenario,
    time_limit: float = 30.0,
    frozen_operations: list[ScheduledOperation] | None = None,
    reschedule_time: int = 0,
    objective: str = "makespan",
) -> OptimizationResult:
    """
    Flexible job-shop optimization using CP-SAT.

    Objectives:
      makespan:
        Minimize final production completion time.

      deadline:
        First minimize total tardiness, then minimize
        makespan without increasing total tardiness.

    Supports:
      - Alternative machine assignments
      - Operation precedence
      - Machine capacity
      - Machine downtime
      - Frozen operations
      - Event-driven rescheduling

    The supplied time limit is shared between both
    optimization stages in deadline mode.
    """

    if objective not in ("makespan", "deadline"):
        raise ValueError(
            "Objective must be 'makespan' or 'deadline'."
        )

    if time_limit <= 0:
        raise ValueError("Time limit must be positive.")

    if reschedule_time < 0:
        raise ValueError("Reschedule time cannot be negative.")

    frozen_operations = (
        list(frozen_operations)
        if frozen_operations is not None
        else []
    )

    valid_operations = {
        (job.id, operation.id): operation
        for job in scenario.jobs
        for operation in job.operations
    }

    frozen = {}

    for item in frozen_operations:
        key = (item.job_id, item.operation_id)

        if key in frozen:
            raise ValueError(
                f"Duplicate frozen operation: {key}"
            )

        if key not in valid_operations:
            raise ValueError(
                f"Unknown frozen operation: {key}"
            )

        operation = valid_operations[key]

        if item.machine_id not in operation.processing_times:
            raise ValueError(
                f"Invalid frozen machine for {key}"
            )

        duration = operation.processing_times[
            item.machine_id
        ]

        if item.end - item.start != duration:
            raise ValueError(
                f"Invalid frozen duration for {key}"
            )

        if item.start < 0 or item.start >= reschedule_time:
            raise ValueError(
                "Frozen operations must start before "
                "reschedule_time and cannot start "
                "before zero."
            )

        frozen[key] = item

    if not scenario.jobs:
        return OptimizationResult(
            schedule=[],
            makespan=0,
            status="OPTIMAL",
            solve_time=0.0,
            objective=objective,
            total_tardiness=0,
            primary_status="OPTIMAL",
            secondary_status=(
                "OPTIMAL" if objective == "deadline"
                else None
            ),
        )

    overall_start = perf_counter()

    model = cp_model.CpModel()

    total_processing = sum(
        max(operation.processing_times.values())
        for job in scenario.jobs
        for operation in job.operations
    )

    latest_downtime_end = max(
        (downtime.end for downtime in scenario.downtimes),
        default=0,
    )

    latest_frozen_end = max(
        (item.end for item in frozen_operations),
        default=0,
    )

    horizon = (
        max(
            latest_downtime_end,
            latest_frozen_end,
            reschedule_time,
        )
        + total_processing
    )

    machine_intervals = {
        machine.id: []
        for machine in scenario.machines
    }

    # Represent unavailable periods as fixed intervals.
    for index, downtime in enumerate(scenario.downtimes):
        interval = model.new_interval_var(
            downtime.start,
            downtime.end - downtime.start,
            downtime.end,
            f"downtime_{downtime.machine_id}_{index}",
        )

        machine_intervals[
            downtime.machine_id
        ].append(interval)

    assignments = {}
    job_end_variables = []
    tardiness_variables = []

    for job in scenario.jobs:
        previous_end = None

        for operation in job.operations:
            key = (job.id, operation.id)

            start = model.new_int_var(
                0,
                horizon,
                f"start_{job.id}_{operation.id}",
            )

            end = model.new_int_var(
                0,
                horizon,
                f"end_{job.id}_{operation.id}",
            )

            if previous_end is not None:
                model.add(start >= previous_end)

            if key in frozen:
                original = frozen[key]

                model.add(start == original.start)
                model.add(end == original.end)

            else:
                model.add(start >= reschedule_time)

            choices = []

            for machine_id, duration in sorted(
                operation.processing_times.items()
            ):
                selected = model.new_bool_var(
                    f"assign_{job.id}_{operation.id}_"
                    f"{machine_id}"
                )

                interval = model.new_optional_interval_var(
                    start,
                    duration,
                    end,
                    selected,
                    f"interval_{job.id}_{operation.id}_"
                    f"{machine_id}",
                )

                choices.append(selected)
                machine_intervals[
                    machine_id
                ].append(interval)

                assignments[(key, machine_id)] = (
                    selected,
                    start,
                    end,
                )

                if key in frozen:
                    model.add(
                        selected == int(
                            machine_id == frozen[
                                key
                            ].machine_id
                        )
                    )

            model.add_exactly_one(choices)
            previous_end = end

        job_end_variables.append(previous_end)

        # Tardiness is max(0, completion - due_date).
        tardiness = model.new_int_var(
            0,
            horizon,
            f"tardiness_{job.id}",
        )

        model.add(
            tardiness >= previous_end - job.due_date
        )

        tardiness_variables.append(tardiness)

    for intervals in machine_intervals.values():
        model.add_no_overlap(intervals)

    makespan_variable = model.new_int_var(
        0,
        horizon,
        "makespan",
    )

    model.add_max_equality(
        makespan_variable,
        job_end_variables,
    )

    total_tardiness_variable = model.new_int_var(
        0,
        horizon * len(scenario.jobs),
        "total_tardiness",
    )

    model.add(
        total_tardiness_variable
        == sum(tardiness_variables)
    )

    def make_solver(seconds):
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = seconds
        solver.parameters.num_search_workers = 4
        return solver

    def extract_solution(solver):
        schedule = []

        for job in scenario.jobs:
            for operation in job.operations:
                key = (job.id, operation.id)

                for machine_id in sorted(
                    operation.processing_times
                ):
                    selected, start, end = assignments[
                        (key, machine_id)
                    ]

                    if solver.boolean_value(selected):
                        schedule.append(
                            ScheduledOperation(
                                job_id=job.id,
                                operation_id=operation.id,
                                machine_id=machine_id,
                                start=solver.value(start),
                                end=solver.value(end),
                            )
                        )
                        break

        schedule.sort(
            key=lambda op: (
                op.start,
                op.machine_id,
                op.job_id,
                op.operation_id,
            )
        )

        return schedule

    def build_result(
        solver,
        status,
        primary_status,
        secondary_status=None,
    ):
        return OptimizationResult(
            schedule=extract_solution(solver),
            makespan=solver.value(makespan_variable),
            status=status,
            solve_time=perf_counter() - overall_start,
            objective=objective,
            total_tardiness=solver.value(
                total_tardiness_variable
            ),
            primary_status=primary_status,
            secondary_status=secondary_status,
        )

    # ====================================================
    # MODE 1: MINIMIZE MAKESPAN
    # ====================================================

    if objective == "makespan":
        model.minimize(makespan_variable)

        solver = make_solver(time_limit)
        status = solver.solve(model)
        status_name = solver.status_name(status)

        if status not in (
            cp_model.OPTIMAL,
            cp_model.FEASIBLE,
        ):
            raise RuntimeError(
                "No feasible schedule found. "
                f"Status: {status_name}"
            )

        return build_result(
            solver,
            status_name,
            primary_status=status_name,
        )

    
    # MODE 2: DEADLINE-AWARE LEXICOGRAPHIC OPTIMIZATION

    # Stage 1: minimize total tardiness.
    model.minimize(total_tardiness_variable)

    primary_solver = make_solver(time_limit)
    primary_status_code = primary_solver.solve(model)

    primary_status = primary_solver.status_name(
        primary_status_code
    )

    if primary_status_code not in (
        cp_model.OPTIMAL,
        cp_model.FEASIBLE,
    ):
        raise RuntimeError(
            "No feasible deadline-aware schedule found. "
            f"Status: {primary_status}"
        )

    # If stage 1 was not proven optimal, report its best solution without claiming lexicographic optimality.
    if primary_status_code != cp_model.OPTIMAL:
        return build_result(
            primary_solver,
            "FEASIBLE",
            primary_status=primary_status,
            secondary_status="NOT_RUN",
        )

    best_tardiness = primary_solver.value(
        total_tardiness_variable
    )

    remaining_time = (
        time_limit - (perf_counter() - overall_start)
    )

    # The first stage used the time budget.
    if remaining_time <= 0.01:
        return build_result(
            primary_solver,
            "FEASIBLE",
            primary_status="OPTIMAL",
            secondary_status="NOT_RUN",
        )

    # Stage 2: preserve optimal tardiness, then minimize makespan.
    model.add(
        total_tardiness_variable == best_tardiness
    )

    model.minimize(makespan_variable)

    secondary_solver = make_solver(remaining_time)
    secondary_status_code = secondary_solver.solve(model)

    secondary_status = secondary_solver.status_name(
        secondary_status_code
    )

    if secondary_status_code in (
        cp_model.OPTIMAL,
        cp_model.FEASIBLE,
    ):
        return build_result(
            secondary_solver,
            secondary_status,
            primary_status="OPTIMAL",
            secondary_status=secondary_status,
        )

    # If stage 2 finds no solution within its time limit, return the feasible stage 1 result.
    return build_result(
        primary_solver,
        "FEASIBLE",
        primary_status="OPTIMAL",
        secondary_status=secondary_status,
    )
