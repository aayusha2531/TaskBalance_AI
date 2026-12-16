import sqlite3

conn = sqlite3.connect("taskbalance.db")
cursor = conn.cursor()

try:
    # Temporary test employee IDs
    test_employees = (
        "TEST_EMP_01",
        "WEEK_TEST_EMP",
        "DAYS_TEST_EMP"
    )

    # Delete prediction history for temporary test employees
    cursor.executemany("""
        DELETE FROM prediction_history
        WHERE employee_id = ?
    """, [(employee_id,) for employee_id in test_employees])

    # Delete their assignments
    cursor.executemany("""
        DELETE FROM assignments
        WHERE employee_id = ?
    """, [(employee_id,) for employee_id in test_employees])

    # Delete temporary test tasks
    test_tasks = (
        "TEST_TASK_01",
        "WEEK_TEST_TASK",
        "DAYS_TASK_1",
        "DAYS_TASK_2",
        "DAYS_TASK_3",
        "DAYS_TASK_4",
        "DAYS_TASK_5",
        "DAYS_TASK_6"
    )

    cursor.executemany("""
        DELETE FROM tasks
        WHERE task_id = ?
    """, [(task_id,) for task_id in test_tasks])

    # Delete temporary test employees
    cursor.executemany("""
        DELETE FROM employees
        WHERE employee_id = ?
    """, [(employee_id,) for employee_id in test_employees])

    conn.commit()
    print("Temporary test data cleaned successfully!")

except Exception as error:
    conn.rollback()
    print("Cleanup failed:", error)

finally:
    conn.close()