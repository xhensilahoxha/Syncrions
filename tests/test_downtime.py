
import pytest

from optiflow.models import (
    Job,
    Machine,
    MachineDowntime,
    Operation,
    ProductionScenario,
)

from optiflow.scheduler import greedy_schedule
from optiflow.optimizer import optimize_schedule
from optiflow.metrics import validate_schedule


@pytest.fixture
def scenario():
    return ProductionScenario(
        machines=[
            Machine(
                id=1,
                name="CNC Machine",
            ),
            Machine(
                id=2,
                name="Assembly Machine",
            ),
        ],
        jobs=[
            Job(
                id=1,
                due_date=30,
                operations=[
                    Operation(
                        id=1,
                        processing_times={1: 8},
                    ),
                    Operation(
                        id=2,
                        processing_times={2: 5},
                    ),
                ],
            )
        ],
        downtimes=[
            MachineDowntime(
                machine_id=1,
                start=3,
                end=15,
            )
        ],
    )


def test_greedy_respects_downtime(scenario):
    schedule = greedy_schedule(scenario)

    validate_schedule(scenario, schedule)

    first = next(
        operation
        for operation in schedule
        if operation.job_id == 1
        and operation.operation_id == 1
    )

    assert first.start >= 15


def test_optimizer_respects_downtime(scenario):
    result = optimize_schedule(scenario)

    validate_schedule(
        scenario,
        result.schedule,
    )

    first = next(
        operation
        for operation in result.schedule
        if operation.job_id == 1
        and operation.operation_id == 1
    )

    assert first.start >= 15


def test_invalid_downtime_rejected():
    with pytest.raises(ValueError):
        MachineDowntime(
            machine_id=1,
            start=10,
            end=5,
        )


def test_unknown_downtime_machine_rejected():
    with pytest.raises(ValueError):
        ProductionScenario(
            machines=[
                Machine(
                    id=1,
                    name="Machine 1",
                )
            ],
            downtimes=[
                MachineDowntime(
                    machine_id=99,
                    start=5,
                    end=10,
                )
            ],
        )


def test_overlapping_downtimes_rejected():
    with pytest.raises(ValueError):
        ProductionScenario(
            machines=[
                Machine(
                    id=1,
                    name="Machine 1",
                )
            ],
            downtimes=[
                MachineDowntime(
                    machine_id=1,
                    start=5,
                    end=12,
                ),
                MachineDowntime(
                    machine_id=1,
                    start=10,
                    end=15,
                ),
            ],
        )


def test_optimizer_handles_late_downtime_horizon():
    scenario = ProductionScenario(
        machines=[
            Machine(
                id=1,
                name="Machine 1",
            )
        ],
        jobs=[
            Job(
                id=1,
                operations=[
                    Operation(
                        id=1,
                        processing_times={1: 8},
                    )
                ],
                due_date=20,
            )
        ],
        downtimes=[
            MachineDowntime(
                machine_id=1,
                start=100,
                end=105,
            )
        ],
    )

    result = optimize_schedule(scenario)

    validate_schedule(
        scenario,
        result.schedule,
    )

    assert result.makespan == 8
