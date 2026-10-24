
import pytest

from optiflow.models import (
    Job,
    Machine,
    Operation,
    ProductionScenario,
)
from optiflow.scheduler import greedy_schedule
from optiflow.rescheduling import reschedule_after_failure
from optiflow.metrics import validate_schedule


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
                due_date=20,
                operations=[
                    Operation(id=1, processing_times={1: 3}),
                    Operation(id=2, processing_times={2: 4}),
                ],
            ),
            Job(
                id=2,
                due_date=30,
                operations=[
                    Operation(id=1, processing_times={1: 3}),
                ],
            ),
        ],
    )


def test_rescheduling_produces_valid_schedule(scenario):
    original = greedy_schedule(scenario)

    result = reschedule_after_failure(
        scenario,
        original,
        machine_id=1,
        failure_time=3,
        repair_duration=5,
    )

    validate_schedule(
        result.scenario,
        result.updated_schedule,
    )

    assert len(result.updated_schedule) == len(original)


def test_completed_operations_remain_unchanged(scenario):
    original = greedy_schedule(scenario)

    result = reschedule_after_failure(
        scenario,
        original,
        machine_id=1,
        failure_time=3,
        repair_duration=5,
    )

    original_first = next(
        op for op in original
        if op.job_id == 1 and op.operation_id == 1
    )

    updated_first = next(
        op for op in result.updated_schedule
        if op.job_id == 1 and op.operation_id == 1
    )

    assert original_first == updated_first


def test_future_operations_respect_failure(scenario):
    original = greedy_schedule(scenario)

    result = reschedule_after_failure(
        scenario,
        original,
        machine_id=1,
        failure_time=3,
        repair_duration=5,
    )

    job_two = next(
        op for op in result.updated_schedule
        if op.job_id == 2
    )

    assert job_two.start >= 8


def test_failure_during_active_operation_rejected(scenario):
    original = greedy_schedule(scenario)

    with pytest.raises(ValueError, match="processing an operation"):
        reschedule_after_failure(
            scenario,
            original,
            machine_id=1,
            failure_time=2,
            repair_duration=5,
        )


def test_invalid_repair_duration_rejected(scenario):
    original = greedy_schedule(scenario)

    with pytest.raises(ValueError, match="Repair duration"):
        reschedule_after_failure(
            scenario,
            original,
            machine_id=1,
            failure_time=3,
            repair_duration=0,
        )


def test_unstarted_operations_not_scheduled_in_past(scenario):
    original = greedy_schedule(scenario)

    result = reschedule_after_failure(
        scenario,
        original,
        machine_id=1,
        failure_time=3,
        repair_duration=5,
    )

    frozen_ids = {
        (op.job_id, op.operation_id)
        for op in result.frozen_operations
    }

    for operation in result.updated_schedule:
        key = (operation.job_id, operation.operation_id)

        if key not in frozen_ids:
            assert operation.start >= 3
