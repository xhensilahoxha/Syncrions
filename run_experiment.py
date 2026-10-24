
from optiflow.simulator import generate_scenario
from optiflow.scheduler import greedy_schedule
from optiflow.optimizer import optimize_schedule


scenario = generate_scenario(
    num_machines=5,
    num_jobs=10,
    seed=42,
)

baseline = greedy_schedule(scenario)
baseline_makespan = max(op.end for op in baseline)

result = optimize_schedule(
    scenario,
    time_limit=30.0,
)

improvement = (
    (baseline_makespan - result.makespan)
    / baseline_makespan
    * 100
)

print("\nOPTIFLOW — SCHEDULING COMPARISON")
print("--------------------------------")
print(f"Machines:          {len(scenario.machines)}")
print(f"Jobs:              {len(scenario.jobs)}")
print(f"Greedy makespan:   {baseline_makespan}")
print(f"CP-SAT makespan:   {result.makespan}")
print(f"Improvement:       {improvement:.2f}%")
print(f"Solver status:     {result.status}")
print(f"Solver time:       {result.solve_time:.3f}s")
