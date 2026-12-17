
from workload_manager import (
    add_assignment,
    get_daily_workload,
    get_weekly_workload
)

from database import init_db

import streamlit as st
import pandas as pd
import sqlite3
import joblib
from datetime import date, timedelta

from prediction_engine import (
    predict_task_completion,
    evaluate_all_employees
)

# ----------------------------------
# APPLICATION CONFIGURATION
# ----------------------------------

st.set_page_config(
    page_title="TaskBalance AI",
    page_icon="📊",
    layout="wide"
)

DATABASE_NAME = "taskbalance.db"

# Initialize database and create missing tables
init_db()

# ----------------------------------
# DATABASE FUNCTIONS
# ----------------------------------

def read_data(query, params=()):
    with sqlite3.connect(DATABASE_NAME) as conn:
        return pd.read_sql_query(query, conn, params=params)


def get_count(table):
    allowed_tables = [
        "employees", "tasks", "assignments",
        "prediction_history"
    ]

    if table not in allowed_tables:
        return 0

    with sqlite3.connect(DATABASE_NAME) as conn:
        result = conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()

    return result[0]


# ----------------------------------
# LOAD AI MODEL
# ----------------------------------

@st.cache_resource
def load_model():
    return joblib.load("random_forest_model.pkl")


# ----------------------------------
# HEADER
# ----------------------------------

st.title("📊 TaskBalance AI")

st.subheader(
    "AI-Based Task Balance and Workforce Management System"
)

st.write(
    "An intelligent workforce management system "
    "combining machine learning, employee management "
    "and workload planning."
)

st.divider()

# ----------------------------------
# NAVIGATION
# ----------------------------------

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Employee Management",
        "Task Management",
        "Workload Planning",
        "AI Prediction",
        "AI Employee Recommendation",
        "Actual Task Outcomes",
        "Prediction History"
    ]
)

# ----------------------------------
# DASHBOARD
# ----------------------------------

if page == "Dashboard":

    st.header("Workforce Overview")

    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)

    total_employees = get_count("employees")
    total_tasks = get_count("tasks")
    total_assignments = get_count("assignments")

    weekly_hours = read_data("""
        SELECT COALESCE(SUM(allocated_hours), 0)
        AS total_hours
        FROM assignments
        WHERE week_start = ?
        AND status = 'Active'
    """, (week_start.isoformat(),))

    assigned_hours = weekly_hours.iloc[0]["total_hours"]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Employees", total_employees)
    col2.metric("Total Tasks", total_tasks)
    col3.metric("Total Assignments", total_assignments)
    col4.metric(
        "Hours Assigned This Week",
        f"{assigned_hours:.1f}"
    )

    st.divider()

    st.subheader("Employee Overview")

    employees = read_data("""
        SELECT
            employee_id,
            employee_name,
            skills,
            daily_capacity_hours,
            weekly_capacity_hours,
            working_days
        FROM employees
        WHERE active = 1
    """)

    if not employees.empty:
        st.dataframe(
            employees,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No employees registered yet.")

    st.divider()

    st.subheader("Task Overview")

    tasks = read_data("""
        SELECT
            task_id,
            task_name,
            priority,
            estimated_hours,
            deadline_date,
            status
        FROM tasks
        ORDER BY deadline_date
    """)

    if not tasks.empty:
        st.dataframe(
            tasks,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No tasks registered yet.")

    st.caption(
        f"Current planning week: {week_start} to {week_end}"
    )


# ----------------------------------
# EMPLOYEE MANAGEMENT
# ----------------------------------

elif page == "Employee Management":

    st.header("👥 Employee Management")

    employees = read_data("""
        SELECT * FROM employees
        ORDER BY employee_name
    """)

    st.subheader("➕ Register New Employee")

    with st.form("add_employee_form"):

        col1, col2 = st.columns(2)

        with col1:
            new_id = st.text_input("Employee ID")
            new_name = st.text_input("Employee Name")
            new_skills = st.text_input("Skills")

        with col2:
            daily_capacity = st.number_input(
                "Daily Working Capacity (Hours)",
                min_value=1.0,
                max_value=24.0,
                value=8.0
            )

            weekly_capacity = st.number_input(
                "Weekly Working Capacity (Hours)",
                min_value=1.0,
                max_value=168.0,
                value=40.0
            )

            working_days = st.number_input(
                "Working Days Per Week",
                min_value=1,
                max_value=7,
                value=5
            )

        add_button = st.form_submit_button(
            "Add Employee",
            use_container_width=True
        )

    if add_button:

        if not new_id.strip() or not new_name.strip():
            st.error("Employee ID and name are required.")

        elif daily_capacity * working_days > weekly_capacity:
            st.error(
                "Weekly capacity cannot be lower than "
                "daily capacity multiplied by working days."
            )

        else:
            try:
                with sqlite3.connect(DATABASE_NAME) as conn:
                    conn.execute("""
                        INSERT INTO employees (
                            employee_id,
                            employee_name,
                            skills,
                            daily_capacity_hours,
                            weekly_capacity_hours,
                            working_days,
                            active
                        )
                        VALUES (?, ?, ?, ?, ?, ?, 1)
                    """, (
                        new_id.strip(),
                        new_name.strip(),
                        new_skills.strip(),
                        daily_capacity,
                        weekly_capacity,
                        working_days
                    ))

                st.success("Employee added successfully!")
                st.rerun()

            except sqlite3.IntegrityError:
                st.error("This Employee ID already exists.")

    st.divider()

    st.subheader("📋 Registered Employees")

    active_employees = employees[
        employees["active"] == 1
    ]

    if not active_employees.empty:
        st.dataframe(
            active_employees[
                [
                    "employee_id",
                    "employee_name",
                    "skills",
                    "daily_capacity_hours",
                    "weekly_capacity_hours",
                    "working_days"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No active employees registered.")

    st.divider()

    st.subheader("✏️ Edit Employee")

    if not active_employees.empty:

        selected_id = st.selectbox(
            "Select Employee",
            active_employees["employee_id"].tolist()
        )

        selected = active_employees[
            active_employees["employee_id"] == selected_id
        ].iloc[0]

        with st.form("edit_employee_form"):

            edit_name = st.text_input(
                "Employee Name",
                value=selected["employee_name"]
            )

            edit_skills = st.text_input(
                "Skills",
                value=selected["skills"] or ""
            )

            edit_daily = st.number_input(
                "Daily Capacity",
                min_value=1.0,
                max_value=24.0,
                value=float(selected["daily_capacity_hours"])
            )

            edit_weekly = st.number_input(
                "Weekly Capacity",
                min_value=1.0,
                max_value=168.0,
                value=float(selected["weekly_capacity_hours"])
            )

            edit_days = st.number_input(
                "Working Days",
                min_value=1,
                max_value=7,
                value=int(selected["working_days"])
            )

            update_button = st.form_submit_button(
                "Save Changes",
                use_container_width=True
            )

        if update_button:

            if not edit_name.strip():
                st.error("Employee name is required.")

            elif edit_daily * edit_days > edit_weekly:
                st.error(
                    "Weekly capacity cannot be lower than "
                    "daily capacity multiplied by working days."
                )

            else:
                with sqlite3.connect(DATABASE_NAME) as conn:
                    conn.execute("""
                        UPDATE employees
                        SET employee_name = ?,
                            skills = ?,
                            daily_capacity_hours = ?,
                            weekly_capacity_hours = ?,
                            working_days = ?
                        WHERE employee_id = ?
                    """, (
                        edit_name.strip(),
                        edit_skills.strip(),
                        edit_daily,
                        edit_weekly,
                        edit_days,
                        selected_id
                    ))

                st.success("Employee updated successfully!")
                st.rerun()

        if st.button("Deactivate Selected Employee"):
            with sqlite3.connect(DATABASE_NAME) as conn:
                conn.execute("""
                    UPDATE employees
                    SET active = 0
                    WHERE employee_id = ?
                """, (selected_id,))

            st.success("Employee deactivated.")
            st.rerun()


# ----------------------------------
# TASK MANAGEMENT
# ----------------------------------

elif page == "Task Management":

    st.header("📋 Task Management")

    tasks = read_data("""
        SELECT * FROM tasks
        ORDER BY deadline_date
    """)

    st.subheader("➕ Register New Task")

    with st.form("add_task_form"):

        col1, col2 = st.columns(2)

        with col1:
            new_task_id = st.text_input("Task ID")
            new_task_name = st.text_input("Task Name")
            description = st.text_area("Task Description")

            required_skills = st.text_input(
                "Required Skills",
                placeholder="e.g. Python, SQL, Machine Learning"
            )

            priority = st.select_slider(
                "Task Priority",
                options=[1, 2, 3, 4, 5],
                value=3
            )

        with col2:
            estimated_hours = st.number_input(
                "Estimated Hours",
                min_value=0.5,
                max_value=500.0,
                value=5.0,
                step=0.5
            )

            deadline = st.date_input(
                "Task Deadline",
                min_value=date.today()
            )

        add_task_button = st.form_submit_button(
            "Add Task",
            use_container_width=True
        )

    if add_task_button:

        if not new_task_id.strip() or not new_task_name.strip():
            st.error("Task ID and task name are required.")

        else:
            try:
                with sqlite3.connect(DATABASE_NAME) as conn:
                    conn.execute("""
                        INSERT INTO tasks (
                            task_id,
                            task_name,
                            description,
                            priority,
                            estimated_hours,
                            deadline_date,
                            status,
                            required_skills
                        )
                        VALUES (?, ?, ?, ?, ?, ?, 'Unassigned', ?)
                    """, (
                        new_task_id.strip(),
                        new_task_name.strip(),
                        description.strip(),
                        priority,
                        estimated_hours,
                        deadline.isoformat(),
                        required_skills.strip()
                    ))

                st.success("Task added successfully!")
                st.rerun()

            except sqlite3.IntegrityError:
                st.error("This Task ID already exists.")

    st.divider()

    st.subheader("📋 Registered Tasks")

    if not tasks.empty:

        st.dataframe(
            tasks[
                [
                    "task_id",
                    "task_name",
                    "required_skills",
                    "priority",
                    "estimated_hours",
                    "deadline_date",
                    "status"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No tasks registered yet.")

    st.divider()

    st.subheader("✏️ Edit Task")

    if not tasks.empty:

        selected_task_id = st.selectbox(
            "Select Task",
            tasks["task_id"].tolist()
        )

        selected_task = tasks[
            tasks["task_id"] == selected_task_id
        ].iloc[0]

        with st.form("edit_task_form"):

            edit_name = st.text_input(
                "Task Name",
                value=selected_task["task_name"]
            )

            edit_description = st.text_area(
                "Description",
                value=selected_task["description"] or ""
            )

            edit_required_skills = st.text_input(
                "Required Skills",
                value=selected_task["required_skills"] or "",
                placeholder="e.g. Python, SQL, Machine Learning"
            )

            edit_priority = st.select_slider(
                "Priority",
                options=[1, 2, 3, 4, 5],
                value=int(selected_task["priority"])
            )

            edit_hours = st.number_input(
                "Estimated Hours",
                min_value=0.5,
                max_value=500.0,
                value=float(selected_task["estimated_hours"]),
                step=0.5
            )

            current_deadline = selected_task["deadline_date"]

            edit_deadline = st.date_input(
                "Deadline",
                value=date.fromisoformat(current_deadline)
                if current_deadline
                else date.today()
            )

            statuses = [
                "Unassigned",
                "In Progress",
                "Completed",
                "On Hold",
                "Cancelled"
            ]

            current_status = selected_task["status"]

            if current_status not in statuses:
                statuses.append(current_status)

            edit_status = st.selectbox(
                "Task Status",
                statuses,
                index=statuses.index(current_status)
            )

            update_task_button = st.form_submit_button(
                "Save Task Changes",
                use_container_width=True
            )

        if update_task_button:

            if not edit_name.strip():
                st.error("Task name is required.")

            else:
                with sqlite3.connect(DATABASE_NAME) as conn:
                    conn.execute("""
                        UPDATE tasks
                        SET task_name = ?,
                            description = ?,
                            required_skills = ?,
                            priority = ?,
                            estimated_hours = ?,
                            deadline_date = ?,
                            status = ?
                        WHERE task_id = ?
                    """, (
                        edit_name.strip(),
                        edit_description.strip(),
                        edit_required_skills.strip(),
                        edit_priority,
                        edit_hours,
                        edit_deadline.isoformat(),
                        edit_status,
                        selected_task_id
                    ))

                st.success("Task updated successfully!")
                st.rerun()


# ----------------------------------
# WORKLOAD PLANNING
# ----------------------------------

elif page == "Workload Planning":

    st.header("📅 Daily and Weekly Workload Planning")

    selected_date = st.date_input(
        "Select Planning Date",
        value=date.today()
    )

    work_date = selected_date.isoformat()

    st.divider()

    st.subheader("➕ Assign Task to Employee")

    employees = read_data("""
        SELECT employee_id, employee_name
        FROM employees
        WHERE active = 1
        ORDER BY employee_name
    """)

    tasks = read_data("""
        SELECT task_id, task_name, estimated_hours, status
        FROM tasks
        WHERE status NOT IN ('Completed', 'Cancelled')
        ORDER BY task_name
    """)

    if employees.empty:
        st.warning("Please register an employee first.")

    elif tasks.empty:
        st.warning("Please register an available task first.")

    else:

        employee_options = employees["employee_id"].tolist()
        task_options = tasks["task_id"].tolist()

        employee_names = dict(zip(
            employees["employee_id"],
            employees["employee_name"]
        ))

        task_names = dict(zip(
            tasks["task_id"],
            tasks["task_name"]
        ))

        with st.form("assignment_form"):

            selected_employee = st.selectbox(
                "Select Employee",
                employee_options,
                format_func=lambda x: f"{employee_names[x]} ({x})"
            )

            selected_task = st.selectbox(
                "Select Task",
                task_options,
                format_func=lambda x: f"{task_names[x]} ({x})"
            )

            allocated_hours = st.number_input(
                "Hours to Allocate",
                min_value=0.5,
                max_value=24.0,
                value=2.0,
                step=0.5
            )

            assign_button = st.form_submit_button(
                "Assign Task",
                use_container_width=True
            )

        if assign_button:

            result = add_assignment(
                selected_task,
                selected_employee,
                work_date,
                allocated_hours
            )

            if result == "Assignment created successfully!":
                st.success(result)

                with sqlite3.connect(DATABASE_NAME) as conn:
                    conn.execute("""
                        UPDATE tasks
                        SET status = 'In Progress'
                        WHERE task_id = ?
                        AND status = 'Unassigned'
                    """, (selected_task,))

                st.rerun()

            else:
                st.error(result)

    st.divider()

    st.subheader("☀️ Daily Workload Overview")

    daily_data = pd.DataFrame(
        get_daily_workload(work_date)
    )

    if not daily_data.empty:

        st.dataframe(
            daily_data,
            use_container_width=True,
            hide_index=True
        )

        st.bar_chart(
            daily_data.set_index("employee_name")[
                ["assigned_hours", "available_hours"]
            ]
        )

    else:
        st.info("No active employees available.")

    st.divider()

    st.subheader("📊 Weekly Workload Overview")

    weekly_data = pd.DataFrame(
        get_weekly_workload(work_date)
    )

    if not weekly_data.empty:

        st.dataframe(
            weekly_data,
            use_container_width=True,
            hide_index=True
        )

        st.bar_chart(
            weekly_data.set_index("employee_name")[
                ["assigned_hours", "available_hours"]
            ]
        )

    else:
        st.info("No weekly workload data available.")

    st.divider()

    st.subheader("📋 Assignment Details")

    assignment_data = read_data("""
        SELECT
            a.assignment_id,
            t.task_name,
            e.employee_name,
            a.work_date,
            a.allocated_hours,
            a.status
        FROM assignments a
        JOIN tasks t ON a.task_id = t.task_id
        JOIN employees e ON a.employee_id = e.employee_id
        WHERE a.work_date = ?
        ORDER BY a.work_date
    """, (work_date,))

    if not assignment_data.empty:

        st.dataframe(
            assignment_data,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No assignments for this date yet.")


# ----------------------------------
# AI PREDICTION
# ----------------------------------

elif page == "AI Prediction":

    st.header("AI Task Completion Prediction")

    st.write(
        "Select a task and an employee to predict "
        "the likelihood of completing the task on time."
    )

    employees = read_data("""
        SELECT employee_id, employee_name
        FROM employees
        WHERE active = 1
        ORDER BY employee_name
    """)

    tasks = read_data("""
        SELECT task_id, task_name, status
        FROM tasks
        WHERE status NOT IN ('Completed', 'Cancelled')
        ORDER BY task_name
    """)

    if employees.empty or tasks.empty:
        st.warning(
            "Please register at least one active employee "
            "and one available task."
        )

    else:

        employee_names = dict(zip(
            employees["employee_id"],
            employees["employee_name"]
        ))

        task_names = dict(zip(
            tasks["task_id"],
            tasks["task_name"]
        ))

        selected_employee = st.selectbox(
            "Select Employee",
            employees["employee_id"].tolist(),
            format_func=lambda x: employee_names[x]
        )

        selected_task = st.selectbox(
            "Select Task",
            tasks["task_id"].tolist(),
            format_func=lambda x: task_names[x]
        )

        if st.button("Generate Prediction"):

            result = predict_task_completion(
                selected_task,
                selected_employee
            )

            if "error" in result:
                st.error(result["error"])

            else:

                st.subheader("Prediction Results")

                st.write(
                    "**Employee:**",
                    result["employee_name"]
                )

                st.write(
                    "**Task:**",
                    result["task_name"]
                )

                st.write(
                    "**Skill Match:**",
                    round(result["skill_match"], 2),
                    "/ 5"
                )

                st.write(
                    "**Current Workload:**",
                    result["current_workload"],
                    "/ 10"
                )

                st.write(
                    "**Available Weekly Hours:**",
                    result["available_hours"]
                )

                probability = (
                    result["on_time_probability"] * 100
                )

                if result["predicted_result"] == 1:
                    st.success(
                        "Likely to complete the task on time."
                    )
                else:
                    st.warning(
                        "There is a risk of task delay."
                    )

                st.metric(
                    "On-Time Completion Probability",
                    f"{probability:.1f}%"
                )

                # SAVE PREDICTION AND FEATURE SNAPSHOT
                with sqlite3.connect(DATABASE_NAME) as conn:

                    conn.execute("""
                        INSERT INTO prediction_history (
                            task_id,
                            employee_id,
                            predicted_result,
                            on_time_probability,
                            prediction_date,
                            skill_match,
                            task_priority,
                            current_workload,
                            available_hours,
                            estimated_hours,
                            deadline_days
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        selected_task,
                        selected_employee,
                        result["predicted_result"],
                        result["on_time_probability"],
                        date.today().isoformat(),
                        result["skill_match"],
                        result["task_priority"],
                        result["current_workload"],
                        result["available_hours"],
                        result["estimated_hours"],
                        result["deadline_days"]
                    ))

                st.success("Prediction saved to history.")


# ----------------------------------
# AI EMPLOYEE RECOMMENDATION
# ----------------------------------

elif page == "AI Employee Recommendation":

    st.header("AI Employee Recommendation")

    st.write(
        "Select a task to evaluate and rank all active employees "
        "by their predicted on-time probability."
    )

    tasks = read_data("""
        SELECT task_id, task_name
        FROM tasks
        WHERE status NOT IN ('Completed', 'Cancelled')
        ORDER BY task_name
    """)

    if tasks.empty:
        st.warning("No available tasks found.")

    else:

        task_names = dict(
            zip(tasks["task_id"], tasks["task_name"])
        )

        selected_task = st.selectbox(
            "Select Task",
            tasks["task_id"].tolist(),
            format_func=lambda x: f"{task_names[x]} ({x})"
        )

        if st.button("Evaluate All Employees"):

            result = evaluate_all_employees(selected_task)

            if "error" in result:
                st.error(result["error"])

            else:

                st.subheader(
                    f"Recommendations for: {result['task_name']}"
                )

                st.metric(
                    "Employees Evaluated",
                    result["total_evaluated"]
                )

                results_df = pd.DataFrame(result["results"])

                st.dataframe(
                    results_df,
                    use_container_width=True,
                    hide_index=True
                )

                st.caption(
                    "Ranked by model-estimated on-time probability. "
                    "Use these predictions as decision support, "
                    "not as a replacement for managerial judgment."
                )


# ----------------------------------
# ACTUAL TASK OUTCOMES
# ----------------------------------

elif page == "Actual Task Outcomes":

    st.header("Actual Employee Task Outcomes")

    st.write(
        "Record the actual result for each employee assigned to a task. "
        "Each employee-task combination is tracked separately."
    )

    assigned_pairs = read_data("""
        SELECT DISTINCT
            a.task_id,
            t.task_name,
            a.employee_id,
            e.employee_name
        FROM assignments a
        JOIN tasks t ON a.task_id = t.task_id
        JOIN employees e ON a.employee_id = e.employee_id
        ORDER BY t.task_name, e.employee_name
    """)

    if assigned_pairs.empty:

        st.info("No active employee-task assignments were found.")

    else:

        assigned_pairs["selection_label"] = (
            assigned_pairs["task_name"].astype(str)
            + " — "
            + assigned_pairs["employee_name"].astype(str)
            + " ("
            + assigned_pairs["task_id"].astype(str)
            + " / "
            + assigned_pairs["employee_id"].astype(str)
            + ")"
        )

        selected_label = st.selectbox(
            "Select assigned task and employee",
            assigned_pairs["selection_label"].tolist()
        )

        selected_pair = assigned_pairs[
            assigned_pairs["selection_label"] == selected_label
        ].iloc[0]

        task_id = selected_pair["task_id"]
        employee_id = selected_pair["employee_id"]

        existing = read_data("""
            SELECT actual_outcome, actual_completion_date
            FROM task_outcomes
            WHERE task_id = ? AND employee_id = ?
        """, (task_id, employee_id))

        existing_outcome = (
            existing.iloc[0]["actual_outcome"]
            if not existing.empty else "On Time"
        )

        outcome_options = [
            "On Time",
            "Late",
            "Not Completed"
        ]

        if existing_outcome not in outcome_options:
            existing_outcome = "On Time"

        with st.form("record_actual_outcome_form"):

            actual_outcome = st.selectbox(
                "Actual outcome",
                outcome_options,
                index=outcome_options.index(existing_outcome)
            )

            existing_date = (
                existing.iloc[0]["actual_completion_date"]
                if not existing.empty else None
            )

            default_date = date.today()

            if existing_date:
                try:
                    default_date = date.fromisoformat(
                        str(existing_date)
                    )
                except ValueError:
                    pass

            completion_date = st.date_input(
                "Actual completion date",
                value=default_date,
                disabled=(actual_outcome == "Not Completed")
            )

            save_outcome = st.form_submit_button(
                "Save Actual Outcome",
                use_container_width=True
            )

        if save_outcome:

            saved_date = (
                None
                if actual_outcome == "Not Completed"
                else completion_date.isoformat()
            )

            try:

                with sqlite3.connect(DATABASE_NAME) as conn:

                    # CREATE TRAINING EXAMPLES TABLE
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS task_training_examples (
                            task_id TEXT NOT NULL,
                            employee_id TEXT NOT NULL,
                            skill_match REAL,
                            task_priority REAL,
                            current_workload REAL,
                            available_hours REAL,
                            estimated_hours REAL,
                            deadline_days REAL,
                            completed_on_time INTEGER NOT NULL,
                            PRIMARY KEY (task_id, employee_id)
                        )
                    """)

                    # SAVE ACTUAL OUTCOME
                    conn.execute("""
                        INSERT INTO task_outcomes (
                            task_id,
                            employee_id,
                            actual_outcome,
                            actual_completion_date,
                            outcome_recorded_at
                        )
                        VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                        ON CONFLICT(task_id, employee_id)
                        DO UPDATE SET
                            actual_outcome = excluded.actual_outcome,
                            actual_completion_date = excluded.actual_completion_date,
                            outcome_recorded_at = CURRENT_TIMESTAMP
                    """, (
                        task_id,
                        employee_id,
                        actual_outcome,
                        saved_date
                    ))

                    # FIND LATEST COMPLETE PREDICTION SNAPSHOT
                    prediction = conn.execute("""
                        SELECT
                            skill_match,
                            task_priority,
                            current_workload,
                            available_hours,
                            estimated_hours,
                            deadline_days
                        FROM prediction_history
                        WHERE task_id = ?
                        AND employee_id = ?
                        AND skill_match IS NOT NULL
                        AND task_priority IS NOT NULL
                        AND current_workload IS NOT NULL
                        AND available_hours IS NOT NULL
                        AND estimated_hours IS NOT NULL
                        AND deadline_days IS NOT NULL
                        ORDER BY prediction_id DESC
                        LIMIT 1
                    """, (
                        task_id,
                        employee_id
                    )).fetchone()

                    if prediction:

                        completed_on_time = (
                            1 if actual_outcome == "On Time" else 0
                        )

                        conn.execute("""
                            INSERT INTO task_training_examples (
                                task_id,
                                employee_id,
                                skill_match,
                                task_priority,
                                current_workload,
                                available_hours,
                                estimated_hours,
                                deadline_days,
                                completed_on_time
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                            ON CONFLICT(task_id, employee_id)
                            DO UPDATE SET
                                skill_match = excluded.skill_match,
                                task_priority = excluded.task_priority,
                                current_workload = excluded.current_workload,
                                available_hours = excluded.available_hours,
                                estimated_hours = excluded.estimated_hours,
                                deadline_days = excluded.deadline_days,
                                completed_on_time = excluded.completed_on_time
                        """, (
                            task_id,
                            employee_id,
                            *prediction,
                            completed_on_time
                        ))

                    else:

                        st.warning(
                            "Outcome saved, but no complete prediction "
                            "snapshot was found. Generate a prediction "
                            "for this employee and task before recording "
                            "its outcome if you want to use it for training."
                        )

                        conn.execute("""
                            DELETE FROM task_training_examples
                            WHERE task_id = ?
                            AND employee_id = ?
                        """, (
                            task_id,
                            employee_id
                        ))

                st.success(
                    "Actual task outcome saved successfully!"
                )

                if prediction:
                    st.success(
                        "Actual outcome linked to its prediction "
                        "features for future model training."
                    )

                st.rerun()

            except sqlite3.Error as error:
                st.error(
                    f"Could not save outcome: {error}"
                )

    st.subheader("Recorded Employee Task Outcomes")

    outcomes = read_data("""
        SELECT
            t.task_name,
            e.employee_name,
            o.actual_outcome,
            o.actual_completion_date,
            o.outcome_recorded_at
        FROM task_outcomes o
        JOIN tasks t ON o.task_id = t.task_id
        JOIN employees e ON o.employee_id = e.employee_id
        ORDER BY o.outcome_recorded_at DESC
    """)

    if outcomes.empty:

        st.info("No actual outcomes have been recorded yet.")

    else:

        st.dataframe(
            outcomes,
            use_container_width=True,
            hide_index=True
        )

        st.metric(
            "Recorded Outcomes",
            len(outcomes)
        )
        st.divider()

    st.subheader("📥 Export Actual Outcomes for Model Training")

    training_data = read_data("""
        SELECT
            skill_match,
            task_priority,
            current_workload,
            available_hours,
            estimated_hours,
            deadline_days,
            completed_on_time
        FROM task_training_examples
    """)

    if not training_data.empty:

        st.metric(
            "Available Training Examples",
            len(training_data)
        )

        csv_data = training_data.to_csv(index=False)

        st.download_button(
            label="Download Training Data (CSV)",
            data=csv_data,
            file_name="actual_task_outcomes.csv",
            mime="text/csv",
            use_container_width=True
        )

    else:
        st.info(
            "No complete prediction-linked training examples available yet."
        )


# ----------------------------------
# PREDICTION HISTORY
# ----------------------------------

elif page == "Prediction History":

    st.header("Prediction History")

    st.write(
        "View previously generated AI task completion predictions."
    )

    history = read_data("""
        SELECT
            ph.prediction_id,
            t.task_name,
            e.employee_name,
            CASE
                WHEN ph.predicted_result = 1 THEN 'Likely on time'
                ELSE 'Risk of delay'
            END AS predicted_outcome,
            ROUND(ph.on_time_probability * 100, 1)
                AS probability_percent,
            ph.prediction_date
        FROM prediction_history ph
        LEFT JOIN tasks t ON ph.task_id = t.task_id
        LEFT JOIN employees e ON ph.employee_id = e.employee_id
        ORDER BY ph.prediction_id DESC
    """)

    if history.empty:

        st.info("No predictions have been generated yet.")

    else:

        st.dataframe(
            history,
            use_container_width=True,
            hide_index=True
        )

        st.metric(
            "Total Predictions",
            len(history)
        )
