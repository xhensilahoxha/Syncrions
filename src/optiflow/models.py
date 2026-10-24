
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Machine:
    id: int
    name: str


@dataclass(frozen=True)
class MachineDowntime:
    machine_id: int
    start: int
    end: int

    def __post_init__(self):
        if self.start < 0:
            raise ValueError("Downtime start cannot be negative.")

        if self.end <= self.start:
            raise ValueError("Downtime end must be after start.")


@dataclass(frozen=True)
class Operation:
    id: int
    processing_times: dict[int, int]

    def __post_init__(self):
        if not self.processing_times:
            raise ValueError(
                "An operation needs at least one eligible machine."
            )

        if any(time <= 0 for time in self.processing_times.values()):
            raise ValueError("Processing times must be positive.")


@dataclass
class Job:
    id: int
    operations: list[Operation]
    due_date: int

    def __post_init__(self):
        if not self.operations:
            raise ValueError(
                "A job must contain at least one operation."
            )

        if self.due_date < 0:
            raise ValueError("Due date cannot be negative.")


@dataclass
class ProductionScenario:
    machines: list[Machine]
    jobs: list[Job] = field(default_factory=list)
    downtimes: list[MachineDowntime] = field(default_factory=list)

    def __post_init__(self):
        machine_ids = [machine.id for machine in self.machines]

        if not machine_ids or len(machine_ids) != len(set(machine_ids)):
            raise ValueError(
                "Machine IDs must be unique and nonempty."
            )

        if len({job.id for job in self.jobs}) != len(self.jobs):
            raise ValueError("Job IDs must be unique.")

        valid_ids = set(machine_ids)

        for job in self.jobs:
            operation_ids = [
                op.id for op in job.operations
            ]

            if len(operation_ids) != len(set(operation_ids)):
                raise ValueError(
                    "Operation IDs must be unique within each job."
                )

            for operation in job.operations:
                if not set(operation.processing_times).issubset(
                    valid_ids
                ):
                    raise ValueError(
                        f"Job {job.id} references an unknown machine."
                    )

        # Validate downtime machine references.
        for downtime in self.downtimes:
            if downtime.machine_id not in valid_ids:
                raise ValueError(
                    f"Downtime references unknown machine "
                    f"{downtime.machine_id}"
                )

        # Prevent overlapping downtime intervals.
        for machine_id in valid_ids:
            periods = sorted(
                (
                    d for d in self.downtimes
                    if d.machine_id == machine_id
                ),
                key=lambda d: d.start,
            )

            for previous, current in zip(
                periods, periods[1:]
            ):
                if previous.end > current.start:
                    raise ValueError(
                        f"Overlapping downtime periods "
                        f"for machine {machine_id}"
                    )
