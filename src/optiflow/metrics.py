
from collections import defaultdict

from optiflow.models import ProductionScenario
from optiflow.scheduler import ScheduledOperation


def validate_schedule(
    scenario: ProductionScenario,
    schedule: list[ScheduledOperation],
) -> None:
    """
    Verify assignment, processing time, job precedence,
    machine capacity, and downtime constraints.
    """

    expected = {
        (job.id, operation.id): (job, operation)
        for job in scenario.jobs
        for operation in job.operations
    }

    actual = {}

    # Validate operation assignments.
    for item in schedule:
        key = (item.job_id, item.operation_id)

        if key not in expected:
            raise ValueError(
                f"Unknown operation: {key}"
            )

        if key in actual:
            raise ValueError(
                f"Duplicate operation: {key}"
            )

        _, operation = expected[key]

        if item.machine_id not in operation.processing_times:
            raise ValueError(
                f"Ineligible machine for {key}"
            )

        duration = operation.processing_times[
            item.machine_id
        ]

        if (
            item.start < 0
            or item.end - item.start != duration
        ):
            raise ValueError(
                f"Invalid timing for {key}"
            )

        actual[key] = item

    if set(actual) != set(expected):
        raise ValueError(
            "Schedule is missing operations"
        )

    # Validate operation precedence within jobs.
    for job in scenario.jobs:
        for previous, current in zip(
            job.operations,
            job.operations[1:],
        ):
            earlier = actual[(job.id, previous.id)]
            later = actual[(job.id, current.id)]

            if earlier.end > later.start:
                raise ValueError(
                    f"Precedence violated for job {job.id}"
                )

    # Validate machine capacity.
    by_machine = defaultdict(list)

    for item in schedule:
        by_machine[item.machine_id].append(item)

    for machine_id, operations in by_machine.items():
        ordered = sorted(
            operations,
            key=lambda item: item.start,
        )

        for previous, current in zip(
            ordered,
            ordered[1:],
        ):
            if previous.end > current.start:
                raise ValueError(
                    f"Machine {machine_id} has "
                    f"overlapping tasks"
                )

    # Validate machine downtime.
    for item in schedule:
        for downtime in scenario.downtimes:
            if item.machine_id != downtime.machine_id:
                continue

            overlaps = (
                item.start < downtime.end
                and item.end > downtime.start
            )

            if overlaps:
                raise ValueError(
                    f"Operation {item.job_id}/"
                    f"{item.operation_id} overlaps "
                    f"machine downtime"
                )


def calculate_metrics(
    scenario: ProductionScenario,
    schedule: list[ScheduledOperation],
) -> dict:
    """Compute performance metrics for a valid schedule."""

    validate_schedule(scenario, schedule)

    makespan = max(
        (operation.end for operation in schedule),
        default=0,
    )

    job_completion = {}

    for item in schedule:
        job_completion[item.job_id] = max(
            job_completion.get(item.job_id, 0),
            item.end,
        )

    total_tardiness = sum(
        max(
            0,
            job_completion[job.id] - job.due_date,
        )
        for job in scenario.jobs
    )

    late_jobs = sum(
        job_completion[job.id] > job.due_date
        for job in scenario.jobs
    )

    busy_time = defaultdict(int)

    for item in schedule:
        busy_time[item.machine_id] += (
            item.end - item.start
        )

    machine_utilization = {
        machine.id: (
            busy_time[machine.id] / makespan * 100
            if makespan > 0
            else 0.0
        )
        for machine in scenario.machines
    }

    average_utilization = (
        sum(machine_utilization.values())
        / len(scenario.machines)
    )

    return {
        "makespan": makespan,
        "total_tardiness": total_tardiness,
        "late_jobs": late_jobs,
        "average_utilization": average_utilization,
        "machine_utilization": machine_utilization,
    }
