
import pytest

from optiflow.models import (
    Job,
    Machine,
    MachineDowntime,
    Operation,
    ProductionScenario,
)
from optiflow.optimizer import optimize_schedule
from optiflow.scheduler import ScheduledOperation
from optiflow.metrics import (
    calculate_metrics,
    validate_schedule,
)


@pytest.fixture
def deadline_scenario():
    return ProductionScenario(
        machines=[
            Machine(id=1, name="Machine 1"),
        ],
        jobs=[
            Job(
                id=1,
                due_date=100,
                operations=[
                    Operation(
                        id=1,
                        processing_times={1: 8},
                    ),
                ],
            ),
            Job(
                id=2,
                due_date=2,
                operations=[
                    Operation(
                        id=1,
                        processing_times={1: 2},
                    ),
                ],
            ),
        ],
    )


def test_default_objective_is_makespan(deadline_scenario):
    result = optimize_schedule(deadline_scenario)

    assert result.objective == "makespan"
    assert result.makespan == 10
    validate_schedule(deadline_scenario, result.schedule)


def test_deadline_objective_prioritizes_urgent_job(
    deadline_scenario,
):
    result = optimize_schedule(
        deadline_scenario,
        objective="deadline",
    )

    assert result.status == "OPTIMAL"
    assert result.total_tardiness == 0
    assert result.makespan == 10

    urgent_job = next(
        op for op in result.schedule
        if op.job_id == 2
    )

    assert urgent_job.start == 0
    assert urgent_job.end == 2


def test_deadline_metrics_match_optimizer(deadline_scenario):
    result = optimize_schedule(
        deadline_scenario,
        objective="deadline",
    )

    metrics = calculate_metrics(
        deadline_scenario,
        result.schedule,
    )

    assert (
        metrics["total_tardiness"]
        == result.total_tardiness
    )
    assert metrics["makespan"] == result.makespan


def test_deadline_optimization_respects_downtime(
    deadline_scenario,
):
    scenario = ProductionScenario(
        machines=deadline_scenario.machines,
        jobs=deadline_scenario.jobs,
        downtimes=[
            MachineDowntime(
                machine_id=1,
                start=2,
                end=5,
            )
        ],
    )

    result = optimize_schedule(
        scenario,
        objective="deadline",
    )

    validate_schedule(scenario, result.schedule)
    assert result.status == "OPTIMAL"


def test_deadline_optimization_preserves_frozen_work(
    deadline_scenario,
):
    frozen = ScheduledOperation(
        job_id=2,
        operation_id=1,
        machine_id=1,
        start=0,
        end=2,
    )

    result = optimize_schedule(
        deadline_scenario,
        frozen_operations=[frozen],
        reschedule_time=2,
        objective="deadline",
    )

    validate_schedule(
        deadline_scenario,
        result.schedule,
    )

    updated = next(
        op for op in result.schedule
        if op.job_id == 2
    )

    assert updated == frozen


def test_invalid_objective_rejected(deadline_scenario):
    with pytest.raises(ValueError, match="Objective"):
        optimize_schedule(
            deadline_scenario,
            objective="unknown",
        )
