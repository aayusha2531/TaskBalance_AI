import sqlite3
import joblib
import pandas as pd
from datetime import date, timedelta

DATABASE_NAME = "taskbalance.db"
MODEL_NAME = "random_forest_model.pkl"

FEATURES = [
    "skill_match",
    "task_priority",
    "current_workload",
    "available_hours",
    "estimated_hours",
    "deadline_days"
]


def calculate_skill_match(employee_skills, required_skills):
    if not required_skills.strip():
        return 3.0

    employee_set = {
        skill.strip().lower()
        for skill in employee_skills.split(",")
        if skill.strip()
    }

    required_set = {
        skill.strip().lower()
        for skill in required_skills.split(",")
        if skill.strip()
    }

    if not required_set:
        return 3.0

    matched = employee_set.intersection(required_set)

    return (len(matched) / len(required_set)) * 5


def predict_task_completion(task_id, employee_id):

    with sqlite3.connect(DATABASE_NAME) as conn:

        task = conn.execute("""
            SELECT task_name, priority, estimated_hours,
                   deadline_date, required_skills
            FROM tasks
            WHERE task_id = ?
        """, (task_id,)).fetchone()

        employee = conn.execute("""
            SELECT employee_name, skills,
                   weekly_capacity_hours
            FROM employees
            WHERE employee_id = ? AND active = 1
        """, (employee_id,)).fetchone()

        if task is None:
            return {"error": "Task not found."}

        if employee is None:
            return {"error": "Employee not found or inactive."}

        task_name, priority, estimated_hours, deadline, required_skills = task

        employee_name, employee_skills, weekly_capacity = employee

        today = date.today()

        if not deadline:
            return {"error": "Task deadline is missing."}

        deadline_days = (
            date.fromisoformat(deadline) - today
        ).days

        if deadline_days < 0:
            return {"error": "Task deadline has already passed."}

        week_start = today - timedelta(days=today.weekday())

        workload = conn.execute("""
            SELECT COALESCE(SUM(allocated_hours), 0)
            FROM assignments
            WHERE employee_id = ?
            AND week_start = ?
            AND status = 'Active'
        """, (
            employee_id,
            week_start.isoformat()
        )).fetchone()[0]

        current_workload = (
            max(1, min(10, round(
                (workload / weekly_capacity) * 10
            )))
            if weekly_capacity > 0 else 1
        )

        available_hours = max(
            0,
            weekly_capacity - workload
        )

        skill_match = calculate_skill_match(
            employee_skills or "",
            required_skills or ""
        )

    model = joblib.load(MODEL_NAME)

    input_data = pd.DataFrame([{
        "skill_match": skill_match,
        "task_priority": priority,
        "current_workload": current_workload,
        "available_hours": available_hours,
        "estimated_hours": estimated_hours,
        "deadline_days": deadline_days
    }])

    prediction = int(model.predict(input_data)[0])

    probabilities = model.predict_proba(input_data)[0]

    on_time_probability = float(
        probabilities[list(model.classes_).index(1)]
    )

    return {
        "task_name": task_name,
        "employee_name": employee_name,
        "skill_match": skill_match,
        "current_workload": current_workload,
        "available_hours": available_hours,
        "predicted_result": prediction,
        "on_time_probability": on_time_probability
    }
