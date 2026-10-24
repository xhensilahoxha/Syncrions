
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from optiflow.metrics import calculate_metrics, validate_schedule
from optiflow.models import MachineDowntime, ProductionScenario
from optiflow.optimizer import optimize_schedule
from optiflow.rescheduling import reschedule_after_failure
from optiflow.scheduler import greedy_schedule
from optiflow.simulator import generate_scenario


st.set_page_config(
    page_title="Syncrion | Industrial Scheduling and Optimization",
    page_icon="🏭",
    layout="wide",
)


OBJECTIVES = {
    "Minimize makespan": "makespan",
    "Deadline-aware (tardiness, then makespan)": "deadline",
}


# ============================================================
# DATA HELPERS
# ============================================================

def schedule_table(schedule):
    return pd.DataFrame(
        [
            {
                "Job": op.job_id,
                "Operation": op.operation_id,
                "Machine": op.machine_id,
                "Start": op.start,
                "End": op.end,
                "Duration": op.end - op.start,
            }
            for op in schedule
        ],
        columns=[
            "Job", "Operation", "Machine",
            "Start", "End", "Duration",
        ],
    )


def job_deadline_table(scenario, schedule):
    """Calculate each job's completion time and delay relative to its due date."""
    completion_by_job = {}
    for operation in schedule:
        completion_by_job[operation.job_id] = max(
            completion_by_job.get(operation.job_id, 0), operation.end
        )

    rows = []
    for job in sorted(scenario.jobs, key=lambda item: item.id):
        completion = completion_by_job.get(job.id)
        if completion is None:
            raise ValueError(f"No scheduled operations found for Job {job.id}.")
        rows.append({
            "Job": f"Job {job.id}",
            "Due Date": job.due_date,
            "Completion Time": completion,
            "Tardiness": max(0, completion - job.due_date),
        })
    return pd.DataFrame(rows)


def gantt(
    schedule,
    scenario,
    title,
    frozen=(),
    interrupted=(),
    failure_time=None,
):
    """Visualize machine schedules and disruptions."""

    fig = go.Figure()

    frozen_keys = {
        (op.job_id, op.operation_id)
        for op in frozen
    }

    colors = px.colors.qualitative.Plotly

    for op in schedule:
        is_frozen = (
            op.job_id, op.operation_id
        ) in frozen_keys

        fig.add_trace(
            go.Bar(
                x=[op.end - op.start],
                y=[f"Machine {op.machine_id}"],
                base=[op.start],
                orientation="h",
                marker_color=(
                    "#64748b"
                    if is_frozen
                    else colors[
                        (op.job_id - 1) % len(colors)
                    ]
                ),
                text=f"J{op.job_id} O{op.operation_id}",
                name=f"Job {op.job_id}",
                hovertemplate=(
                    f"Job {op.job_id}, "
                    f"operation {op.operation_id}<br>"
                    f"Start {op.start}, end {op.end}<br>"
                    f"Frozen: {is_frozen}"
                    "<extra></extra>"
                ),
                showlegend=False,
            )
        )

    # Discarded partial work
    for op in interrupted:
        fig.add_trace(
            go.Bar(
                x=[op.lost_processing_time],
                y=[f"Machine {op.machine_id}"],
                base=[op.original_start],
                orientation="h",
                marker_color="#f59e0b",
                marker_pattern_shape="x",
                name="Discarded partial work",
                text="LOST WORK",
                showlegend=False,
                hovertemplate=(
                    f"Discarded processing: "
                    f"{op.lost_processing_time}"
                    "<extra></extra>"
                ),
            )
        )

    # Machine downtime
    for period in scenario.downtimes:
        fig.add_trace(
            go.Bar(
                x=[period.end - period.start],
                y=[f"Machine {period.machine_id}"],
                base=[period.start],
                orientation="h",
                marker_color="#dc2626",
                marker_pattern_shape="/",
                text="DOWNTIME",
                name="Downtime",
                showlegend=False,
                hovertemplate=(
                    f"Downtime: {period.start}–{period.end}"
                    "<extra></extra>"
                ),
            )
        )

    if failure_time is not None:
        fig.add_vline(
            x=failure_time,
            line_color="#dc2626",
            line_dash="dash",
        )

    fig.update_layout(
        title=title,
        xaxis_title="Production time units",
        barmode="overlay",
        height=max(
            370,
            len(scenario.machines) * 65,
        ),
        margin=dict(
            l=20, r=20, t=55, b=40
        ),
    )

    fig.update_yaxes(
        categoryorder="array",
        categoryarray=[
            f"Machine {m.id}"
            for m in scenario.machines
        ],
        autorange="reversed",
    )

    return fig


def solve(scenario, limit, objective):
    """Run CP-SAT with a selected objective."""

    result = optimize_schedule(
        scenario,
        time_limit=limit,
        objective=objective,
    )

    validate_schedule(
        scenario,
        result.schedule,
    )

    return {
        "solution": result,
        "metrics": calculate_metrics(
            scenario,
            result.schedule,
        ),
    }


def show_quality(label, item):
    """Display the performance of one CP-SAT objective."""

    metrics = item["metrics"]
    solution = item["solution"]

    st.markdown(f"**{label}**")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Makespan",
        metrics["makespan"],
    )

    c2.metric(
        "Total tardiness",
        metrics["total_tardiness"],
    )

    c3.metric(
        "Late jobs",
        metrics["late_jobs"],
    )

    c4.metric(
        "Solve time",
        f"{solution.solve_time:.3f}s",
    )

    st.caption(
        f"Status: {solution.status} | "
        f"Primary: {solution.primary_status} | "
        f"Secondary: {solution.secondary_status or '—'}"
    )


# ============================================================
# 1. CREATE A PRODUCTION SCENARIO
# ============================================================

st.sidebar.title("🏭 Syncrion")
st.sidebar.caption("Explore production scheduling and optimization in a simulated factory.")
st.sidebar.subheader("Factory configuration")

num_machines = st.sidebar.slider("Machines", 2, 10, 5)
num_jobs = st.sidebar.slider("Jobs", 2, 25, 10)
seed = st.sidebar.number_input("Random seed", min_value=0, value=42, step=1)
time_limit = st.sidebar.slider("CP-SAT time limit per solve (seconds)", 1, 60, 10)

create = st.sidebar.button(
    "Generate production scenario", type="primary", width="stretch"
)

st.title("🏭 Syncrion")
st.caption("Industrial Production Scheduling and Optimization")
st.write(
    "Syncrion explores how mathematical optimization can help organize production "
    "operations across available machines. You can compare scheduling strategies, "
    "choose whether to prioritize production completion time or delivery deadlines, "
    "and simulate how machine disruptions affect the schedule."
)

if create:
    with st.spinner("Generating and solving the same scenario for both objectives..."):
        try:
            scenario = generate_scenario(
                num_machines=num_machines,
                num_jobs=num_jobs,
                seed=int(seed),
            )
            greedy = greedy_schedule(scenario)
            validate_schedule(scenario, greedy)
            results = {
                "makespan": solve(scenario, float(time_limit), "makespan"),
                "deadline": solve(scenario, float(time_limit), "deadline"),
            }
            st.session_state["optiflow_run"] = {
                "scenario": scenario,
                "greedy": greedy,
                "greedy_metrics": calculate_metrics(scenario, greedy),
                "results": results,
                "limit": float(time_limit),
                "settings": (num_machines, num_jobs, int(seed)),
            }
            st.session_state.pop("optiflow_failure", None)
            st.session_state.pop("optiflow_failure_key", None)
            st.session_state.pop("optiflow_failure_signature", None)
        except (RuntimeError, ValueError) as error:
            st.error(f"Could not generate a production scenario: {error}")
            st.stop()

if "optiflow_run" not in st.session_state:
    st.info("Start by choosing the number of machines and jobs in the sidebar, then generate a production scenario to explore its schedule.")
    st.stop()

run = st.session_state["optiflow_run"]
scenario = run["scenario"]

st.info(
    f"Active factory: **{len(scenario.machines)} machines**, "
    f"**{len(scenario.jobs)} jobs**, seed **{run['settings'][2]}**. "
    "If you change these settings, generate a new scenario to apply them."
)

# This selector affects the active schedule immediately, without a new solver run.
OBJECTIVES = {
    "Minimize makespan": "makespan",
    "Minimize tardiness, then makespan": "deadline",
}

st.subheader("Choose a production objective")
objective_label = st.radio(
    "Which outcome should the optimizer prioritize?",
    list(OBJECTIVES),
    key="optiflow_objective_choice",
    horizontal=True,
)
selected = OBJECTIVES[objective_label]
active = run["results"][selected]
original = active["solution"].schedule

if selected == "makespan":
    st.caption(
        "This objective aims to finish all production as early as possible, "
        "although individual orders may still miss their deadlines."
    )
else:
    st.caption(
        "This objective prioritizes reducing total delivery delays. It then seeks to "
        "shorten production time without worsening the tardiness achieved in the first stage."
    )

# Prevent an old recovery result from being shown for a different objective.
if st.session_state.get("optiflow_failure_key") not in (None, selected):
    st.session_state.pop("optiflow_failure", None)
    st.session_state.pop("optiflow_failure_key", None)

production_tab, comparison_tab, disruption_tab = st.tabs([
    "1 · Production Scheduling",
    "2 · Compare Objectives",
    "3 · Disruption & Recovery",
])

# ============================================================
# 2. PRODUCTION SCHEDULING — THE ACTIVE OBJECTIVE ONLY
# ============================================================

with production_tab:
    st.header("Production schedule")
    st.write(
        "Here you can examine the production schedule generated for your selected objective. "
        "The timeline shows when each operation starts and finishes on its assigned machine. "
        "Change the objective above to view the alternative schedule."
    )

    show_quality(objective_label, active)
    st.plotly_chart(
        gantt(original, scenario, f"Production timeline — {objective_label}"),
        width="stretch",
    )

    st.subheader("Delivery deadlines by job")
    st.write(
        "This table compares when each job finishes with its delivery deadline. "
        "A job is late only when its completion time is greater than its due date. "
        "Tardiness shows how many production time units the job finishes after that deadline."
    )
    deadlines = job_deadline_table(scenario, original)
    st.dataframe(deadlines, width="stretch", hide_index=True)
    st.caption(
        f"{(deadlines['Tardiness'] > 0).sum()} of {len(deadlines)} jobs finish late. "
        f"Their combined tardiness is {deadlines['Tardiness'].sum()} production time units. "
        "Gaps between operations on the timeline are machine idle time, not delivery delay."
    )
    st.download_button(
        "Download job deadlines CSV",
        deadlines.to_csv(index=False),
        "job_deadlines.csv",
        "text/csv",
    )

    st.download_button(
        "Download selected schedule CSV",
        schedule_table(original).to_csv(index=False),
        "selected_production_schedule.csv",
        "text/csv",
    )

# ============================================================
# 3. OBJECTIVE COMPARISON — ALL METHODS, SAME SCENARIO
# ============================================================

with comparison_tab:
    st.header("Compare scheduling strategies")
    st.write(
        "This section compares the Greedy scheduling approach with two CP-SAT objectives "
        "using the same factory scenario. The results show how the different approaches "
        "affect production completion time, delivery delays, and machine utilization."
    )

    comparison = pd.DataFrame([
        {
            "Algorithm": "Greedy",
            **{k: run["greedy_metrics"][k] for k in (
                "makespan", "total_tardiness", "late_jobs", "average_utilization"
            )},
        },
        *[
            {
                "Algorithm": (
                    "CP-SAT Makespan" if name == "makespan" else "CP-SAT Deadline-Aware"
                ),
                **{k: result["metrics"][k] for k in (
                    "makespan", "total_tardiness", "late_jobs", "average_utilization"
                )},
            }
            for name, result in run["results"].items()
        ],
    ])
    st.dataframe(comparison.round(2), width="stretch", hide_index=True)

    left, right = st.columns(2)
    with left:
        fig = px.bar(
            comparison, x="Algorithm", y="makespan", text="makespan",
            title="Makespan — lower is better",
        )
        st.plotly_chart(fig, width="stretch")
    with right:
        fig = px.bar(
            comparison, x="Algorithm", y="total_tardiness", text="total_tardiness",
            title="Total tardiness — lower is better",
        )
        st.plotly_chart(fig, width="stretch")

    gantt_makespan, gantt_deadline, gantt_greedy = st.tabs([
        "CP-SAT Makespan", "CP-SAT Deadline-Aware", "Greedy"
    ])
    with gantt_makespan:
        st.plotly_chart(
            gantt(run["results"]["makespan"]["solution"].schedule,
                  scenario, "Makespan-optimized schedule"),
            width="stretch",
        )
    with gantt_deadline:
        st.plotly_chart(
            gantt(run["results"]["deadline"]["solution"].schedule,
                  scenario, "Deadline-aware schedule"),
            width="stretch",
        )
    with gantt_greedy:
        st.plotly_chart(gantt(run["greedy"], scenario, "Greedy schedule"), width="stretch")

    st.download_button(
        "Download comparison CSV",
        comparison.to_csv(index=False),
        "objective_comparison.csv",
        "text/csv",
    )

# ============================================================
# 4. DISRUPTION — SELECT WHAT HAPPENS TO THE MACHINE
# ============================================================

with disruption_tab:
    st.header("Simulate a machine disruption")
    st.write(
        "Here you can simulate a period when a machine is unavailable and examine how "
        "the production schedule responds. Recovery uses the objective you selected "
        "above, while the disruption mode determines how the interruption is handled."
    )
    st.info(f"The current schedule and recovery analysis use the **{objective_label}** objective.")

    mode = st.radio(
        "Disruption mode",
        ["Planned downtime", "Dynamic rescheduling", "Failure during operation"],
        key="optiflow_disruption_mode",
    )

    explanations = {
        "Planned downtime": (
            "The machine is known to be unavailable for a specified period, so the "
            "optimizer creates a new schedule that works around this restriction."
        ),
        "Dynamic rescheduling": (
            "The machine becomes unavailable while it is idle. Work already started "
            "on unaffected machines is preserved, and remaining operations are rescheduled."
        ),
        "Failure during operation": (
            "The machine fails during an operation. Work completed on that operation "
            "before the failure is lost, and it must restart after the disruption. "
            "Ongoing work on unaffected machines is preserved."
        ),
    }
    st.caption(explanations[mode])

    machine_id = st.selectbox(
        "Affected machine", [m.id for m in scenario.machines],
        format_func=lambda n: f"Machine {n}",
        key="optiflow_failed_machine",
    )

    failure_time = None
    if mode == "Planned downtime":
        failure_time = st.number_input(
            "Downtime starts at", min_value=0, value=10, step=1,
            key="optiflow_downtime_start",
        )
    elif mode == "Dynamic rescheduling":
        times = [
            t for t in range(active["metrics"]["makespan"] + 1)
            if not any(
                op.machine_id == machine_id and op.start < t < op.end
                for op in original
            )
        ]
        if times:
            failure_time = st.selectbox(
                "Failure time (machine idle)", times,
                key="optiflow_idle_failure_time",
            )
        else:
            st.warning("No eligible idle failure time is available.")
    else:
        times = sorted({
            t for op in original if op.machine_id == machine_id
            for t in range(op.start + 1, op.end)
        })
        if times:
            failure_time = st.selectbox(
                "Failure time (during processing)", times,
                key="optiflow_active_failure_time",
            )
        else:
            st.warning("No operation has an interior integer failure time on this machine.")

    repair_duration = st.number_input(
        "Repair duration", min_value=1, value=10, step=1,
        key="optiflow_repair_duration",
    )

    disruption_signature = (
        selected, mode, machine_id,
        None if failure_time is None else int(failure_time),
        int(repair_duration),
    )
    if (st.session_state.get("optiflow_failure_signature") is not None
            and st.session_state["optiflow_failure_signature"] != disruption_signature):
        st.session_state.pop("optiflow_failure", None)
        st.session_state.pop("optiflow_failure_key", None)
        st.session_state.pop("optiflow_failure_signature", None)

    if st.button(
        "Simulate & reschedule", disabled=failure_time is None,
        type="primary", key="optiflow_run_failure",
    ):
        st.session_state.pop("optiflow_failure", None)
        st.session_state.pop("optiflow_failure_key", None)
        with st.spinner("Solving disrupted production schedule..."):
            try:
                if mode == "Planned downtime":
                    disrupted = ProductionScenario(
                        machines=scenario.machines,
                        jobs=scenario.jobs,
                        downtimes=[
                            *scenario.downtimes,
                            MachineDowntime(
                                machine_id=machine_id,
                                start=int(failure_time),
                                end=int(failure_time + repair_duration),
                            ),
                        ],
                    )
                    evaluation = solve(disrupted, run["limit"], selected)
                    outcome = {
                        "scenario": disrupted,
                        "schedule": evaluation["solution"].schedule,
                        "metrics": evaluation["metrics"],
                        "status": evaluation["solution"].status,
                        "frozen": [], "interrupted": [], "lost_time": 0,
                        "affected": None, "event_time": None,
                    }
                else:
                    recovery = reschedule_after_failure(
                        scenario,
                        original,
                        machine_id=machine_id,
                        failure_time=int(failure_time),
                        repair_duration=int(repair_duration),
                        time_limit=run["limit"],
                        interruption_policy=(
                            "restart" if mode == "Failure during operation" else "reject"
                        ),
                        objective=selected,
                    )
                    outcome = {
                        "scenario": recovery.scenario,
                        "schedule": recovery.updated_schedule,
                        "metrics": calculate_metrics(
                            recovery.scenario, recovery.updated_schedule
                        ),
                        "status": recovery.solver_status,
                        "frozen": recovery.frozen_operations,
                        "interrupted": recovery.interrupted_operations,
                        "lost_time": recovery.lost_processing_time,
                        "affected": recovery.affected_operations,
                        "event_time": int(failure_time),
                    }

                outcome["mode"] = mode
                st.session_state["optiflow_failure"] = outcome
                st.session_state["optiflow_failure_key"] = selected
                st.session_state["optiflow_failure_signature"] = disruption_signature
            except (RuntimeError, ValueError) as error:
                st.error(f"Simulation failed: {error}")

    failure = st.session_state.get("optiflow_failure")
    if failure and st.session_state.get("optiflow_failure_key") == selected:
        st.divider()
        st.subheader("Recovery results")
        old = active["metrics"]
        new = failure["metrics"]

        a, b, c, d = st.columns(4)
        a.metric("Original makespan", old["makespan"])
        b.metric("Recovered makespan", new["makespan"])
        c.metric("Makespan change", f"{new['makespan'] - old['makespan']:+d}")
        d.metric("Lost processing time", failure["lost_time"])

        st.caption(
            f"Mode: {failure['mode']} | Objective: {objective_label} | "
            f"Recovery solver: {failure['status']}"
        )

        if failure["affected"] is not None:
            st.write(
                f"Preserved operations: **{len(failure['frozen'])}** · "
                f"Replanned operations: **{failure['affected']}**"
            )

        if failure["interrupted"]:
            st.warning(
                "An operation was interrupted while running. The processing completed "
                "before the failure is discarded, and the operation must restart. "
                "Lost processing time is reported separately."
            )
            st.dataframe(
                pd.DataFrame([vars(op) for op in failure["interrupted"]]),
                width="stretch", hide_index=True,
            )

        if (active["solution"].status != "OPTIMAL"
                or failure["status"] != "OPTIMAL"):
            st.warning(
                "At least one schedule was found without proof of optimality. "
                "Some differences between these results may reflect the optimizer's time limit."
            )

        before, after = st.tabs(["Before disruption", "After disruption"])
        with before:
            st.plotly_chart(
                gantt(original, scenario, "Original selected-objective schedule"),
                width="stretch",
            )
        with after:
            st.plotly_chart(
                gantt(
                    failure["schedule"], failure["scenario"], "Recovered schedule",
                    frozen=failure["frozen"],
                    interrupted=failure["interrupted"],
                    failure_time=failure["event_time"],
                ),
                width="stretch",
            )

        st.caption(
            "In the recovered timeline, gray bars show preserved operations, orange bars "
            "show discarded processing, red bars indicate machine downtime, and the other "
            "colors represent scheduled jobs."
        )

        st.subheader("Job deadlines after disruption")
        st.write(
            "Compare each job's original completion time with its completion time after "
            "the disruption to see which delivery deadlines are affected."
        )
        original_deadlines = job_deadline_table(scenario, original)
        recovered_deadlines = job_deadline_table(
            failure["scenario"], failure["schedule"]
        )
        deadline_impact = original_deadlines.merge(
            recovered_deadlines,
            on=["Job", "Due Date"],
            suffixes=(" Before", " After"),
            validate="one_to_one",
        )
        st.dataframe(deadline_impact, width="stretch", hide_index=True)

        impact = pd.DataFrame([
            {
                "Scenario": "Original",
                "Makespan": old["makespan"],
                "Tardiness": old["total_tardiness"],
                "Late Jobs": old["late_jobs"],
            },
            {
                "Scenario": "Recovered",
                "Makespan": new["makespan"],
                "Tardiness": new["total_tardiness"],
                "Late Jobs": new["late_jobs"],
            },
        ])
        st.dataframe(impact, width="stretch", hide_index=True)
        st.download_button(
            "Download recovered schedule CSV",
            schedule_table(failure["schedule"]).to_csv(index=False),
            "recovered_schedule.csv", "text/csv",
        )
        st.download_button(
            "Download recovery comparison CSV",
            impact.to_csv(index=False),
            "recovery_comparison.csv", "text/csv",
        )
    else:
        st.info("Select a disruption mode and its settings, then click **Simulate & reschedule** to see how the production plan changes.")

st.divider()
st.caption(
    "Syncrion is a demonstration of flexible job-shop scheduling, mathematical optimization, and machine disruption recovery."
)
