
import sqlite3
from datetime import date, timedelta

DATABASE_NAME = "taskbalance.db"


def get_week_start(work_date):
    selected_date = date.fromisoformat(work_date)
    monday = selected_date - timedelta(days=selected_date.weekday())
    return monday.isoformat()


def get_daily_workload(work_date):
    with sqlite3.connect(DATABASE_NAME) as conn:
        conn.row_factory = sqlite3.Row

        employees = conn.execute("""
            SELECT
                e.employee_id,
                e.employee_name,
                e.daily_capacity_hours,
                COALESCE(SUM(a.allocated_hours), 0) AS assigned_hours
            FROM employees e
            LEFT JOIN assignments a
                ON e.employee_id = a.employee_id
                AND a.work_date = ?
                AND a.status = 'Active'
            WHERE e.active = 1
            GROUP BY e.employee_id
        """, (work_date,)).fetchall()

    results = []

    for employee in employees:
        assigned = employee["assigned_hours"]
        capacity = employee["daily_capacity_hours"]

        results.append({
            "employee_id": employee["employee_id"],
            "employee_name": employee["employee_name"],
            "daily_capacity": capacity,
            "assigned_hours": assigned,
            "available_hours": capacity - assigned
        })

    return results


def get_weekly_workload(work_date):
    week_start = get_week_start(work_date)
    week_end = (
        date.fromisoformat(week_start) + timedelta(days=6)
    ).isoformat()

    with sqlite3.connect(DATABASE_NAME) as conn:
        conn.row_factory = sqlite3.Row

        employees = conn.execute("""
            SELECT
                e.employee_id,
                e.employee_name,
                e.weekly_capacity_hours,
                COALESCE(SUM(a.allocated_hours), 0) AS assigned_hours
            FROM employees e
            LEFT JOIN assignments a
                ON e.employee_id = a.employee_id
                AND a.work_date BETWEEN ? AND ?
                AND a.status = 'Active'
            WHERE e.active = 1
            GROUP BY e.employee_id
        """, (week_start, week_end)).fetchall()

    results = []

    for employee in employees:
        assigned = employee["assigned_hours"]
        capacity = employee["weekly_capacity_hours"]

        results.append({
            "employee_id": employee["employee_id"],
            "employee_name": employee["employee_name"],
            "weekly_capacity": capacity,
            "assigned_hours": assigned,
            "available_hours": capacity - assigned
        })

    return results



def add_assignment(task_id, employee_id, work_date, allocated_hours):
    selected_date = date.fromisoformat(work_date)

    if allocated_hours <= 0:
        return "Allocated hours must be greater than zero."

    week_start = get_week_start(work_date)

    with sqlite3.connect(DATABASE_NAME) as conn:
        employee = conn.execute("""
            SELECT daily_capacity_hours, weekly_capacity_hours,
                   working_days
            FROM employees
            WHERE employee_id = ? AND active = 1
        """, (employee_id,)).fetchone()

        if employee is None:
            return "Employee not found or inactive."

        task = conn.execute("""
            SELECT estimated_hours
            FROM tasks
            WHERE task_id = ?
        """, (task_id,)).fetchone()

        if task is None:
            return "Task not found."

        daily_assigned = conn.execute("""
            SELECT COALESCE(SUM(allocated_hours), 0)
            FROM assignments
            WHERE employee_id = ?
            AND work_date = ?
            AND status = 'Active'
        """, (employee_id, work_date)).fetchone()[0]

        weekly_assigned = conn.execute("""
            SELECT COALESCE(SUM(allocated_hours), 0)
            FROM assignments
            WHERE employee_id = ?
            AND week_start = ?
            AND status = 'Active'
        """, (employee_id, week_start)).fetchone()[0]

        task_assigned = conn.execute("""
            SELECT COALESCE(SUM(allocated_hours), 0)
            FROM assignments
            WHERE task_id = ?
            AND status = 'Active'
        """, (task_id,)).fetchone()[0]

        assigned_days = conn.execute("""
            SELECT COUNT(DISTINCT work_date)
            FROM assignments
            WHERE employee_id = ?
            AND week_start = ?
            AND status = 'Active'
        """, (employee_id, week_start)).fetchone()[0]

        if daily_assigned + allocated_hours > employee[0]:
            return "Daily capacity would be exceeded."

        if weekly_assigned + allocated_hours > employee[1]:
            return "Weekly capacity would be exceeded."

        if task_assigned + allocated_hours > task[0]:
            return "Task estimated hours would be exceeded."

        # Check whether this is a new working day
        already_assigned_today = conn.execute("""
            SELECT COUNT(*)
            FROM assignments
            WHERE employee_id = ?
            AND work_date = ?
            AND status = 'Active'
        """, (employee_id, work_date)).fetchone()[0]

        if already_assigned_today == 0 and assigned_days >= employee[2]:
            return "Employee working-day limit would be exceeded."

        conn.execute("""
            INSERT INTO assignments (
                task_id, employee_id, work_date,
                week_start, allocated_hours
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            task_id, employee_id, work_date,
            week_start, allocated_hours
        ))

    return "Assignment created successfully!"
