
import pytest

from optiflow.models import (
    Job,
    Machine,
    Operation,
    ProductionScenario,
)


def test_valid_production_scenario():
    machine = Machine(id=1, name="CNC Machine")

    operation = Operation(
        id=1,
        processing_times={1: 5},
    )

    job = Job(
        id=1,
        operations=[operation],
        due_date=10,
    )

    scenario = ProductionScenario(
        machines=[machine],
        jobs=[job],
    )

    assert len(scenario.machines) == 1
    assert len(scenario.jobs) == 1


def test_operation_rejects_invalid_processing_time():
    with pytest.raises(ValueError):
        Operation(id=1, processing_times={1: -5})


def test_scenario_rejects_unknown_machine():
    operation = Operation(id=1, processing_times={99: 5})
    job = Job(id=1, operations=[operation], due_date=10)

    with pytest.raises(ValueError):
        ProductionScenario(
            machines=[Machine(id=1, name="CNC Machine")],
            jobs=[job],
        )


def test_scenario_rejects_duplicate_machine_ids():
    with pytest.raises(ValueError):
        ProductionScenario(
            machines=[
                Machine(id=1, name="Machine A"),
                Machine(id=1, name="Machine B"),
            ]
        )
