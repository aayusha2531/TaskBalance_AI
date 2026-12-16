
import sqlite3
from datetime import date, timedelta

from workload_manager import add_assignment

DB = "taskbalance.db"

employee_id = "DAYS_TEST_EMP"
task_ids = [
    "DAYS_TASK_1",
    "DAYS_TASK_2",
    "DAYS_TASK_3",
    "DAYS_TASK_4",
    "DAYS_TASK_5",
    "DAYS_TASK_6"
]

today = date.today()
monday = today - timedelta(days=today.weekday())

with sqlite3.connect(DB) as conn:
    conn.execute("""
        INSERT OR IGNORE INTO employees (
            employee_id, employee_name, skills,
            daily_capacity_hours, weekly_capacity_hours,
            working_days, active
        )
        VALUES (?, ?, ?, ?, ?, ?, 1)
    """, (
        employee_id, "Working Days Test Employee",
        "Python", 8, 40, 5
    ))

    for i, task_id in enumerate(task_ids):
        conn.execute("""
            INSERT OR IGNORE INTO tasks (
                task_id, task_name, description,
                priority, estimated_hours, deadline_date
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            task_id, f"Working Day Test {i + 1}",
            "Testing working-day limit",
            3, 8, (monday + timedelta(days=6)).isoformat()
        ))

    conn.execute("""
        DELETE FROM assignments
        WHERE employee_id = ?
    """, (employee_id,))

print("TEST 1: Assigning work Monday through Friday")

for i in range(5):
    work_date = (monday + timedelta(days=i)).isoformat()

    result = add_assignment(
        task_ids[i], employee_id, work_date, 6
    )

    print(work_date, result)

print("\nTEST 2: Attempting to assign work on Saturday")

saturday = (monday + timedelta(days=5)).isoformat()

result = add_assignment(
    task_ids[5], employee_id, saturday, 1
)

print("Saturday assignment:", result)

print("\nEXPECTED RESULT:")
print("Employee working-day limit would be exceeded.")
