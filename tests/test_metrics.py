
import pytest

from optiflow.models import (
    Job,
    Machine,
    Operation,
    ProductionScenario,
)
from optiflow.scheduler import (
    ScheduledOperation,
    greedy_schedule,
)
from optiflow.metrics import (
    validate_schedule,
    calculate_metrics,
)


@pytest.fixture
def scenario():
    return ProductionScenario(
        machines=[
            Machine(id=1, name="Machine 1"),
            Machine(id=2, name="Machine 2"),
        ],
        jobs=[
            Job(
                id=1,
                due_date=5,
                operations=[
                    Operation(id=1, processing_times={1: 4}),
                    Operation(id=2, processing_times={2: 3}),
                ],
            ),
            Job(
                id=2,
                due_date=10,
                operations=[
                    Operation(id=1, processing_times={1: 2}),
                ],
            ),
        ],
    )


def test_greedy_schedule_is_valid(scenario):
    schedule = greedy_schedule(scenario)
    validate_schedule(scenario, schedule)


def test_metrics_are_calculated(scenario):
    schedule = greedy_schedule(scenario)
    metrics = calculate_metrics(scenario, schedule)

    assert metrics["makespan"] > 0
    assert metrics["total_tardiness"] >= 0
    assert metrics["late_jobs"] >= 0
    assert 0 <= metrics["average_utilization"] <= 100


def test_overlapping_operations_rejected(scenario):
    schedule = [
        ScheduledOperation(1, 1, 1, 0, 4),
        ScheduledOperation(1, 2, 2, 4, 7),
        ScheduledOperation(2, 1, 1, 1, 3),
    ]

    with pytest.raises(ValueError, match="overlapping"):
        validate_schedule(scenario, schedule)


def test_missing_operation_rejected(scenario):
    schedule = [
        ScheduledOperation(1, 1, 1, 0, 4),
    ]

    with pytest.raises(ValueError, match="missing"):
        validate_schedule(scenario, schedule)


def test_precedence_violation_rejected(scenario):
    schedule = [
        ScheduledOperation(1, 1, 1, 5, 9),
        ScheduledOperation(1, 2, 2, 0, 3),
        ScheduledOperation(2, 1, 1, 0, 2),
    ]

    with pytest.raises(ValueError, match="Precedence"):
        validate_schedule(scenario, schedule)
