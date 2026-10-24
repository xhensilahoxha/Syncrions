
from optiflow.models import (
    Job,
    Machine,
    Operation,
    ProductionScenario,
)
from optiflow.scheduler import greedy_schedule


def test_greedy_scheduler_produces_operations():
    scenario = ProductionScenario(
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
            )
        ],
    )

    schedule = greedy_schedule(scenario)

    assert len(schedule) == 2

    assert schedule[0].end <= schedule[1].start


def test_machine_operations_do_not_overlap():
    scenario = ProductionScenario(
        machines=[Machine(id=1, name="Machine 1")],
        jobs=[
            Job(
                id=1,
                due_date=10,
                operations=[
                    Operation(
                        id=1,
                        processing_times={1: 5},
                    )
                ],
            ),
            Job(
                id=2,
                due_date=15,
                operations=[
                    Operation(
                        id=1,
                        processing_times={1: 4},
                    )
                ],
            ),
        ],
    )

    schedule = greedy_schedule(scenario)

    ordered = sorted(schedule, key=lambda op: op.start)

    assert ordered[0].end <= ordered[1].start
