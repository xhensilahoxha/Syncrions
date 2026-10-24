
import pytest

from optiflow.simulator import generate_scenario


def test_scenario_size():
    scenario = generate_scenario(
        num_machines=5,
        num_jobs=20,
    )

    assert len(scenario.machines) == 5
    assert len(scenario.jobs) == 20


def test_reproducibility():
    first = generate_scenario(seed=42)
    second = generate_scenario(seed=42)

    assert first == second


def test_machine_eligibility():
    scenario = generate_scenario()

    machine_ids = {
        machine.id for machine in scenario.machines
    }

    for job in scenario.jobs:
        for operation in job.operations:
            assert set(
                operation.processing_times
            ).issubset(machine_ids)


@pytest.mark.parametrize(
    "machines,jobs",
    [(0, 5), (5, 0), (-1, 5)],
)
def test_invalid_scenario_sizes(machines, jobs):
    with pytest.raises(ValueError):
        generate_scenario(
            num_machines=machines,
            num_jobs=jobs,
        )
