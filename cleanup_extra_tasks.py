import sqlite3

conn = sqlite3.connect("taskbalance.db")
cursor = conn.cursor()

test_tasks = (
    "T006",
    "T007",
    "WEEK_EXTRA_TASK"
)

try:
    for task_id in test_tasks:
        cursor.execute(
            "DELETE FROM assignments WHERE task_id = ?",
            (task_id,)
        )

        cursor.execute(
            "DELETE FROM prediction_history WHERE task_id = ?",
            (task_id,)
        )

        cursor.execute(
            "DELETE FROM tasks WHERE task_id = ?",
            (task_id,)
        )

    conn.commit()
    print("Extra test tasks cleaned successfully!")

except Exception as error:
    conn.rollback()
    print("Cleanup failed:", error)

finally:
    conn.close()