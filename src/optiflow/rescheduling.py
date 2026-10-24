
from dataclasses import dataclass, field

from optiflow.metrics import validate_schedule
from optiflow.models import MachineDowntime, ProductionScenario
from optiflow.optimizer import optimize_schedule
from optiflow.scheduler import ScheduledOperation


@dataclass(frozen=True)
class InterruptedOperation:
    job_id: int
    operation_id: int
    machine_id: int
    original_start: int
    failure_time: int
    lost_processing_time: int


@dataclass
class ReschedulingResult:
    original_schedule: list[ScheduledOperation]
    updated_schedule: list[ScheduledOperation]
    frozen_operations: list[ScheduledOperation]
    affected_operations: int
    original_makespan: int
    new_makespan: int
    solver_status: str
    solve_time: float
    scenario: ProductionScenario
    interrupted_operations: list[InterruptedOperation] = field(
        default_factory=list
    )
    lost_processing_time: int = 0


def reschedule_after_failure(
    scenario: ProductionScenario,
    original_schedule: list[ScheduledOperation],
    machine_id: int,
    failure_time: int,
    repair_duration: int,
    time_limit: float = 30.0,
    interruption_policy: str = "reject",
    objective: str = "makespan",
) -> ReschedulingResult:
    """
    Replan production after a machine failure.

    Supports:
    - Preserving already-started operations
    - Restarting interrupted operations
    - Machine downtime
    - Makespan or deadline-aware optimization
    """

    if failure_time < 0:
        raise ValueError("Failure time cannot be negative.")

    if repair_duration <= 0:
        raise ValueError("Repair duration must be positive.")

    if time_limit <= 0:
        raise ValueError("Time limit must be positive.")

    if interruption_policy not in {"reject", "restart"}:
        raise ValueError("Unsupported interruption policy.")

    if objective not in {"makespan", "deadline"}:
        raise ValueError("Unsupported optimization objective.")

    if machine_id not in {m.id for m in scenario.machines}:
        raise ValueError("Unknown failed machine.")

    validate_schedule(scenario, original_schedule)

    failure_end = failure_time + repair_duration

    interrupted = [
        op for op in original_schedule
        if op.machine_id == machine_id
        and op.start < failure_time < op.end
    ]

    if interrupted and interruption_policy == "reject":
        raise ValueError(
            "The selected machine is processing an operation "
            "at the failure time. Choose an idle time or use "
            "interruption_policy='restart'."
        )

    interruption_records = [
        InterruptedOperation(
            job_id=op.job_id,
            operation_id=op.operation_id,
            machine_id=op.machine_id,
            original_start=op.start,
            failure_time=failure_time,
            lost_processing_time=failure_time - op.start,
        )
        for op in interrupted
    ]

    interrupted_keys = {
        (op.job_id, op.operation_id)
        for op in interrupted
    }

    frozen_operations = [
        op for op in original_schedule
        if op.start < failure_time
        and (op.job_id, op.operation_id) not in interrupted_keys
    ]

    frozen_keys = {
        (op.job_id, op.operation_id)
        for op in frozen_operations
    }

    disrupted_scenario = ProductionScenario(
        machines=scenario.machines,
        jobs=scenario.jobs,
        downtimes=[
            *scenario.downtimes,
            MachineDowntime(
                machine_id=machine_id,
                start=failure_time,
                end=failure_end,
            ),
        ],
    )

    optimization = optimize_schedule(
        disrupted_scenario,
        time_limit=time_limit,
        frozen_operations=frozen_operations,
        reschedule_time=failure_time,
        objective=objective,
    )

    validate_schedule(
        disrupted_scenario,
        optimization.schedule,
    )

    updated_by_key = {
        (op.job_id, op.operation_id): op
        for op in optimization.schedule
    }

    for original in frozen_operations:
        key = (original.job_id, original.operation_id)

        if updated_by_key[key] != original:
            raise RuntimeError(
                f"Frozen operation was modified: {key}"
            )

    for interrupted in interruption_records:
        key = (interrupted.job_id, interrupted.operation_id)

        restarted = updated_by_key[key]

        if restarted.start < failure_time:
            raise RuntimeError(
                f"Interrupted operation was not restarted: {key}"
            )

    original_makespan = max(
        (op.end for op in original_schedule),
        default=0,
    )

    lost_processing_time = sum(
        op.lost_processing_time
        for op in interruption_records
    )

    return ReschedulingResult(
        original_schedule=original_schedule,
        updated_schedule=optimization.schedule,
        frozen_operations=frozen_operations,
        affected_operations=(
            len(original_schedule) - len(frozen_keys)
        ),
        original_makespan=original_makespan,
        new_makespan=optimization.makespan,
        solver_status=optimization.status,
        solve_time=optimization.solve_time,
        scenario=disrupted_scenario,
        interrupted_operations=interruption_records,
        lost_processing_time=lost_processing_time,
    )
