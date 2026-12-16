
import streamlit as st
import pandas as pd
import joblib

st.set_page_config(
    page_title="TaskBalance AI",
    page_icon="📊",
    layout="wide"
)

# Load model and dataset
@st.cache_resource
def load_model():
    return joblib.load("random_forest_model.pkl")

@st.cache_data
def load_data():
    return pd.read_csv("data/tasks.csv", sep="\t")

model = load_model()
data = load_data()

# Header
st.title("📊 TaskBalance AI")
st.subheader("AI-Based Task Balance and Workforce Management System")

st.write(
    "An intelligent system for task completion prediction "
    "and employee workload analysis."
)

st.divider()

# Dashboard tabs
prediction_tab, workload_tab = st.tabs([
    "🔮 Task Prediction",
    "👥 Employee Workload Dashboard"
])

# ----------------------------------
# TAB 1: TASK PREDICTION
# ----------------------------------

with prediction_tab:

    st.header("Task and Employee Information")

    with st.form("task_form"):

        col1, col2 = st.columns(2)

        with col1:
            task_id = st.text_input("Task ID", "T201")
            employee_id = st.text_input("Employee ID", "E001")

            skill_match = st.slider(
                "Skill Match (1-5)", 1, 5, 3
            )

            task_priority = st.slider(
                "Task Priority (1-5)", 1, 5, 3
            )

            current_workload = st.slider(
                "Current Workload (1-10)", 1, 10, 5
            )

        with col2:
            available_hours = st.number_input(
                "Available Hours", 0, 100, 20
            )

            estimated_hours = st.number_input(
                "Estimated Task Hours", 1, 100, 10
            )

            deadline_days = st.number_input(
                "Deadline (Days)", 1, 365, 7
            )

        submitted = st.form_submit_button(
            "Predict Task Completion",
            use_container_width=True
        )

    if submitted:

        input_data = pd.DataFrame([{
            "skill_match": skill_match,
            "task_priority": task_priority,
            "current_workload": current_workload,
            "available_hours": available_hours,
            "estimated_hours": estimated_hours,
            "deadline_days": deadline_days
        }])

        prediction = model.predict(input_data)[0]
        probabilities = model.predict_proba(input_data)[0]

        on_time_index = list(model.classes_).index(1)
        probability = probabilities[on_time_index] * 100

        st.divider()
        st.header("AI Prediction Results")

        st.write(f"**Task ID:** {task_id}")
        st.write(f"**Employee ID:** {employee_id}")

        col1, col2 = st.columns(2)

        with col1:
            if prediction == 1:
                st.success("Likely to be completed ON TIME")
            else:
                st.warning("May NOT be completed on time")

        with col2:
            st.metric(
                "On-Time Completion Probability",
                f"{probability:.2f}%"
            )

        st.progress(float(probability / 100))

        st.subheader("Workload Recommendation")

        if estimated_hours > available_hours:
            st.warning(
                "Estimated task hours exceed available hours. "
                "Review the employee's allocation."
            )
        elif prediction == 0:
            st.warning(
                "Consider reviewing workload, task priority "
                "and deadline."
            )
        else:
            st.success(
                "The model predicts on-time completion. "
                "Continue monitoring workload."
            )

        st.caption(
            "Predictions are estimates based on the trained dataset."
        )


# ----------------------------------
# TAB 2: EMPLOYEE WORKLOAD DASHBOARD
# ----------------------------------

with workload_tab:

    st.header("Employee Workload Overview")

    # Calculate employee statistics
    workload_summary = (
        data.groupby("employee_id")
        .agg(
            assigned_tasks=("task_id", "count"),
            average_workload=("current_workload", "mean"),
            total_estimated_hours=("estimated_hours", "sum"),
            average_available_hours=("available_hours", "mean")
        )
        .reset_index()
    )

    workload_summary["average_workload"] = (
        workload_summary["average_workload"].round(2)
    )

    workload_summary["average_available_hours"] = (
        workload_summary["average_available_hours"].round(2)
    )

    # Dashboard metrics
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Total Employees",
            workload_summary["employee_id"].nunique()
        )

    with col2:
        st.metric(
            "Total Assigned Tasks",
            len(data)
        )

    with col3:
        st.metric(
            "Average Workload",
            round(data["current_workload"].mean(), 2)
        )

    st.divider()

    # Workload chart
    st.subheader("Employee Workload Comparison")

    chart_data = workload_summary.set_index("employee_id")[
        ["average_workload"]
    ]

    st.bar_chart(chart_data)

    st.divider()

    # Employee details
    st.subheader("Employee Workload Details")

    st.dataframe(
        workload_summary,
        use_container_width=True,
        hide_index=True
    )

    # High workload detection
    st.divider()

    st.subheader("High Workload Employees")

    high_workload = workload_summary[
        workload_summary["average_workload"] >= 8
    ]

    if not high_workload.empty:

        st.warning(
            f"{len(high_workload)} employee(s) have an "
            "average workload of 8 or higher."
        )

        st.dataframe(
            high_workload,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.success(
            "No employees currently meet the high-workload threshold."
        )

    st.caption(
        "Note: This dashboard summarizes the sample dataset. "
        "It does not represent live workforce records."
    )
