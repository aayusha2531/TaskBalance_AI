import sqlite3
from datetime import date, timedelta
from prediction_engine import predict_task_completion

DATABASE_NAME = "taskbalance.db"
TEST_TASK_ID = "TEST_EXPIRED_001"

conn = sqlite3.connect(DATABASE_NAME)
cursor = conn.cursor()

try:
    # Find an active employee
    cursor.execute("""
        SELECT employee_id
        FROM employees
        WHERE active = 1
        LIMIT 1
    """)
    employee = cursor.fetchone()

    if employee is None:
        print("ERROR: No active employee found.")
    else:
        employee_id = employee[0]

        # Remove an old test record if one exists
        cursor.execute(
            "DELETE FROM tasks WHERE task_id = ?",
            (TEST_TASK_ID,)
        )

        # Create a task with an expired deadline
        cursor.execute("""
            INSERT INTO tasks (
                task_id, task_name, description, priority,
                estimated_hours, deadline_date, status, required_skills
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            TEST_TASK_ID,
            "Expired Deadline Test",
            "Temporary testing task",
            3,
            5,
            (date.today() - timedelta(days=3)).isoformat(),
            "Unassigned",
            "Python"
        ))

        conn.commit()

        print("Testing expired deadline...")

        result = predict_task_completion(
            TEST_TASK_ID,
            employee_id
        )

        print("Prediction result:", result)

finally:
    # Remove the temporary task
    cursor.execute(
        "DELETE FROM tasks WHERE task_id = ?",
        (TEST_TASK_ID,)
    )
    conn.commit()
    conn.close()

    print("Temporary test task cleaned up.")