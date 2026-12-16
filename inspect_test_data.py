import sqlite3

conn = sqlite3.connect("taskbalance.db")
cursor = conn.cursor()

print("\n--- TEST PREDICTION HISTORY ---")
cursor.execute("""
    SELECT prediction_id, task_id, employee_id
    FROM prediction_history
    WHERE employee_id LIKE '%TEST%'
       OR employee_id LIKE 'DAYS_%'
       OR employee_id LIKE 'WEEK_%'
       OR task_id LIKE '%TEST%'
       OR task_id LIKE 'DAYS_%'
""")
for row in cursor.fetchall():
    print(row)

print("\n--- WEEKLY TEST TASK ---")
cursor.execute("""
    SELECT task_id, task_name
    FROM tasks
    WHERE task_id = 'WEEK_TEST_TASK'
""")
for row in cursor.fetchall():
    print(row)

conn.close()