
import sqlite3
from datetime import date, timedelta

from workload_manager import add_assignment

DB = "taskbalance.db"

employee_id = "WEEK_TEST_EMP"
task_id = "WEEK_TEST_TASK"
extra_task_id = "WEEK_EXTRA_TASK"

# Find Monday of the current week
today = date.today()
monday = today - timedelta(days=today.weekday())

# Create isolated test records
with sqlite3.connect(DB) as conn:

    conn.execute("""
        INSERT OR IGNORE INTO employees (
            employee_id, employee_name, skills,
            daily_capacity_hours, weekly_capacity_hours,
            working_days, active
        )
        VALUES (?, ?, ?, ?, ?, ?, 1)
    """, (
        employee_id, "Weekly Test Employee",
        "Python", 8, 40, 5
    ))

    conn.execute("""
        INSERT OR IGNORE INTO tasks (
            task_id, task_name, description,
            priority, estimated_hours, deadline_date
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        task_id, "Weekly Capacity Test",
        "Testing weekly workload limit",
        3, 40, (monday + timedelta(days=6)).isoformat()
    ))

    conn.execute("""
        INSERT OR IGNORE INTO tasks (
            task_id, task_name, description,
            priority, estimated_hours, deadline_date
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        extra_task_id, "Extra Test Task",
        "Testing weekly capacity rejection",
        3, 1, (monday + timedelta(days=6)).isoformat()
    ))

    # Clear only this test employee's previous assignments
    conn.execute("""
        DELETE FROM assignments
        WHERE employee_id = ?
    """, (employee_id,))

print("TEST 1: Allocating 8 hours per day")

# Allocate 8 hours Monday through Friday
for day in range(5):
    work_date = (monday + timedelta(days=day)).isoformat()

    result = add_assignment(
        task_id, employee_id, work_date, 8
    )

    print(work_date, result)

print("\nTEST 2: Attempting one extra hour")

# Saturday is used so daily capacity does not trigger first
saturday = (monday + timedelta(days=5)).isoformat()

result = add_assignment(
    extra_task_id, employee_id, saturday, 1
)

print("Extra assignment result:", result)

print("\nEXPECTED RESULT:")
print("Weekly capacity would be exceeded.")
