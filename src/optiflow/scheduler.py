
from dataclasses import dataclass

from optiflow.models import MachineDowntime, ProductionScenario


@dataclass(frozen=True)
class ScheduledOperation:
    job_id: int
    operation_id: int
    machine_id: int
    start: int
    end: int


def find_available_start(
    earliest_start: int,
    duration: int,
    machine_id: int,
    downtimes: list[MachineDowntime],
) -> int:
    """
    Find the earliest start time that does not overlap
    with any downtime interval for the selected machine.
    """

    start = earliest_start

    periods = sorted(
        (
            downtime for downtime in downtimes
            if downtime.machine_id == machine_id
        ),
        key=lambda downtime: downtime.start,
    )

    for downtime in periods:
        # Operation can finish before downtime begins.
        if start + duration <= downtime.start:
            break

        # Operation starts after downtime has ended.
        if start >= downtime.end:
            continue

        # Move operation past the unavailable period.
        start = downtime.end

    return start


def greedy_schedule(
    scenario: ProductionScenario,
) -> list[ScheduledOperation]:
    """
    Generate a feasible production schedule using a
    deterministic, due-date-ordered greedy heuristic.

    Machine downtime intervals are respected.
    """

    machine_available = {
        machine.id: 0
        for machine in scenario.machines
    }

    job_available = {
        job.id: 0
        for job in scenario.jobs
    }

    result = []

    # Process jobs in due-date order.
    for job in sorted(
        scenario.jobs,
        key=lambda job: (job.due_date, job.id),
    ):
        for operation in job.operations:
            candidates = []

            for machine_id, duration in (
                operation.processing_times.items()
            ):
                earliest_start = max(
                    machine_available[machine_id],
                    job_available[job.id],
                )

                start = find_available_start(
                    earliest_start=earliest_start,
                    duration=duration,
                    machine_id=machine_id,
                    downtimes=scenario.downtimes,
                )

                end = start + duration

                candidates.append(
                    (end, start, machine_id)
                )

            # Select the earliest-finishing alternative.
            end, start, machine_id = min(candidates)

            result.append(
                ScheduledOperation(
                    job_id=job.id,
                    operation_id=operation.id,
                    machine_id=machine_id,
                    start=start,
                    end=end,
                )
            )

            machine_available[machine_id] = end
            job_available[job.id] = end

    return result
