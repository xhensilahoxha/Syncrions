
import random

from optiflow.models import (
    Job,
    Machine,
    Operation,
    ProductionScenario,
)


def generate_scenario(
    num_machines: int = 5,
    num_jobs: int = 20,
    min_operations: int = 2,
    max_operations: int = 5,
    seed: int = 42,
) -> ProductionScenario:
    """Generate a reproducible flexible job-shop scenario."""

    if num_machines < 1 or num_jobs < 1:
        raise ValueError("Machines and jobs must be positive.")

    if min_operations < 1 or max_operations < min_operations:
        raise ValueError("Invalid operation count range.")

    rng = random.Random(seed)

    machines = [
        Machine(id=i, name=f"Machine {i}")
        for i in range(1, num_machines + 1)
    ]

    jobs = []

    for job_id in range(1, num_jobs + 1):
        num_operations = rng.randint(min_operations, max_operations)
        operations = []

        for operation_id in range(1, num_operations + 1):
            eligible_count = rng.randint(
                1, min(3, num_machines)
            )

            eligible_machines = rng.sample(
                machines, eligible_count
            )

            processing_times = {
                machine.id: rng.randint(2, 15)
                for machine in eligible_machines
            }

            operations.append(
                Operation(
                    id=operation_id,
                    processing_times=processing_times,
                )
            )

        # An achievable lower bound on the job's own processing time
        min_duration = sum(
            min(op.processing_times.values())
            for op in operations
        )

        # A generated due date, not a guarantee of feasibility
        due_date = max(
            1,
            int(min_duration * rng.uniform(1.5, 3.0))
        )

        jobs.append(
            Job(
                id=job_id,
                operations=operations,
                due_date=due_date,
            )
        )

    return ProductionScenario(
        machines=machines,
        jobs=jobs,
    )
