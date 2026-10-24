
import pytest

from optiflow.models import (
    Job,
    Machine,
    Operation,
    ProductionScenario,
)
from optiflow.scheduler import greedy_schedule
from optiflow.metrics import validate_schedule
from optiflow.rescheduling import reschedule_after_failure


@pytest.fixture
def scenario():
    return ProductionScenario(
        machines=[
            Machine(id=1, name="CNC Machine"),
            Machine(id=2, name="Assembly Machine"),
        ],
        jobs=[
            Job(
                id=1,
                due_date=30,
                operations=[
                    Operation(
                        id=1,
                        processing_times={1: 10},
                    ),
                    Operation(
                        id=2,
                        processing_times={2: 4},
                    ),
                ],
            ),
            Job(
                id=2,
                due_date=40,
                operations=[
                    Operation(
                        id=1,
                        processing_times={2: 8},
                    ),
                ],
            ),
        ],
    )


def test_running_operation_can_restart(scenario):
    original = greedy_schedule(scenario)

    result = reschedule_after_failure(
        scenario=scenario,
        original_schedule=original,
        machine_id=1,
        failure_time=5,
        repair_duration=10,
        interruption_policy="restart",
    )

    validate_schedule(result.scenario, result.updated_schedule)

    restarted = next(
        op for op in result.updated_schedule
        if op.job_id == 1 and op.operation_id == 1
    )

    assert restarted.start >= 15
    assert restarted.end - restarted.start == 10


def test_lost_processing_time_recorded(scenario):
    original = greedy_schedule(scenario)

    result = reschedule_after_failure(
        scenario,
        original,
        machine_id=1,
        failure_time=5,
        repair_duration=10,
        interruption_policy="restart",
    )

    assert len(result.interrupted_operations) == 1
    assert result.lost_processing_time == 5

    interrupted = result.interrupted_operations[0]

    assert interrupted.job_id == 1
    assert interrupted.operation_id == 1
    assert interrupted.original_start == 0


def test_unaffected_running_operation_is_frozen():
    # Use a scenario where the unaffected operation
    # is guaranteed to be running when the failure occurs.

    scenario = ProductionScenario(
        machines=[
            Machine(id=1, name="CNC Machine"),
            Machine(id=2, name="Assembly Machine"),
        ],
        jobs=[
            Job(
                id=1,
                due_date=20,
                operations=[
                    Operation(
                        id=1,
                        processing_times={1: 10},
                    ),
                ],
            ),
            Job(
                id=2,
                due_date=20,
                operations=[
                    Operation(
                        id=1,
                        processing_times={2: 8},
                    ),
                ],
            ),
        ],
    )

    original = greedy_schedule(scenario)

    # Both machines are operating at time 5.
    original_job_two = next(
        op for op in original
        if op.job_id == 2
    )

    assert original_job_two.start < 5 < original_job_two.end

    result = reschedule_after_failure(
        scenario,
        original,
        machine_id=1,
        failure_time=5,
        repair_duration=10,
        interruption_policy="restart",
    )

    updated_job_two = next(
        op for op in result.updated_schedule
        if op.job_id == 2
    )

    # Unaffected running work must remain unchanged.
    assert original_job_two == updated_job_two

    validate_schedule(
        result.scenario,
        result.updated_schedule,
    )

def test_default_policy_rejects_interruption(scenario):
    original = greedy_schedule(scenario)

    with pytest.raises(ValueError, match="processing an operation"):
        reschedule_after_failure(
            scenario,
            original,
            machine_id=1,
            failure_time=5,
            repair_duration=10,
        )


def test_invalid_interruption_policy_rejected(scenario):
    original = greedy_schedule(scenario)

    with pytest.raises(
        ValueError,
        match="Unsupported interruption policy",
    ):
        reschedule_after_failure(
            scenario,
            original,
            machine_id=1,
            failure_time=5,
            repair_duration=10,
            interruption_policy="unknown",
        )


def test_restart_preserves_job_precedence(scenario):
    original = greedy_schedule(scenario)

    result = reschedule_after_failure(
        scenario,
        original,
        machine_id=1,
        failure_time=5,
        repair_duration=10,
        interruption_policy="restart",
    )

    first = next(
        op for op in result.updated_schedule
        if op.job_id == 1 and op.operation_id == 1
    )

    second = next(
        op for op in result.updated_schedule
        if op.job_id == 1 and op.operation_id == 2
    )

    assert second.start >= first.end
