
import sqlite3
from datetime import date

from workload_manager import (
    add_assignment,
    get_daily_workload,
    get_weekly_workload
)

employee_id = "TEST_EMP_01"
task_id = "TEST_TASK_01"
today = date.today().isoformat()

# Create sample employee and task if they don't exist
with sqlite3.connect("taskbalance.db") as conn:
    conn.execute("""
        INSERT OR IGNORE INTO employees (
            employee_id, employee_name, skills,
            daily_capacity_hours, weekly_capacity_hours,
            working_days
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (employee_id, "Test Employee", "Python", 8, 40, 5))

    conn.execute("""
        INSERT OR IGNORE INTO tasks (
            task_id, task_name, description,
            priority, estimated_hours, deadline_date
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        task_id, "Test Task", "Workload calculation test",
        2, 5, "2026-12-10"
    ))

    existing = conn.execute("""
        SELECT COUNT(*) FROM assignments
        WHERE task_id = ? AND employee_id = ?
        AND work_date = ? AND status = 'Active'
    """, (task_id, employee_id, today)).fetchone()[0]

# Assign 3 hours if not already assigned
if existing == 0:
    print(add_assignment(task_id, employee_id, today, 3))
else:
    print("Test assignment already exists.")

print("\nDAILY WORKLOAD")
for employee in get_daily_workload(today):
    if employee["employee_id"] == employee_id:
        print(employee)

print("\nWEEKLY WORKLOAD")
for employee in get_weekly_workload(today):
    if employee["employee_id"] == employee_id:
        print(employee)
