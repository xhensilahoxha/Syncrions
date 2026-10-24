
import pytest

from optiflow.models import (
    Job,
    Machine,
    Operation,
    ProductionScenario,
)
from optiflow.optimizer import optimize_schedule
from optiflow.scheduler import greedy_schedule


def make_scenario():
    return ProductionScenario(
        machines=[
            Machine(id=1, name="Machine 1"),
            Machine(id=2, name="Machine 2"),
        ],
        jobs=[
            Job(
                id=1,
                due_date=20,
                operations=[
                    Operation(
                        id=1,
                        processing_times={1: 5, 2: 3},
                    ),
                    Operation(
                        id=2,
                        processing_times={1: 4},
                    ),
                ],
            ),
            Job(
                id=2,
                due_date=25,
                operations=[
                    Operation(
                        id=1,
                        processing_times={1: 6, 2: 4},
                    )
                ],
            ),
        ],
    )


def test_optimizer_schedules_all_operations():
    scenario = make_scenario()
    result = optimize_schedule(scenario)

    assert len(result.schedule) == 3
    assert result.status == "OPTIMAL"


def test_optimizer_respects_precedence():
    result = optimize_schedule(make_scenario())

    job_operations = sorted(
        [op for op in result.schedule if op.job_id == 1],
        key=lambda op: op.operation_id,
    )

    assert job_operations[0].end <= job_operations[1].start


def test_optimizer_respects_machine_capacity():
    result = optimize_schedule(make_scenario())

    for machine_id in (1, 2):
        operations = sorted(
            [
                op for op in result.schedule
                if op.machine_id == machine_id
            ],
            key=lambda op: op.start,
        )

        for previous, current in zip(
            operations, operations[1:]
        ):
            assert previous.end <= current.start


def test_optimizer_not_worse_than_greedy_small_case():
    scenario = make_scenario()

    greedy = greedy_schedule(scenario)
    optimized = optimize_schedule(scenario)

    greedy_makespan = max(op.end for op in greedy)

    assert optimized.makespan <= greedy_makespan


def test_optimizer_rejects_invalid_time_limit():
    with pytest.raises(ValueError):
        optimize_schedule(make_scenario(), time_limit=0)
