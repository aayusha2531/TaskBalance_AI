
import sqlite3
import pandas as pd
import shutil
from datetime import date, timedelta

DATABASE = "taskbalance.db"
CSV_FILE = "data/tasks.csv"
BACKUP_FILE = "taskbalance_before_population.db"

# Back up the database before making changes
shutil.copy2(DATABASE, BACKUP_FILE)

df = pd.read_csv(CSV_FILE, sep="\t")

required_columns = [
    "employee_id", "employee_name",
    "task_id", "task_name",
    "task_priority", "estimated_hours",
    "deadline_days"
]

missing = [col for col in required_columns if col not in df.columns]
if missing:
    raise ValueError(f"Missing CSV columns: {missing}")

skill_sets = [
    "Python, SQL, Data Analysis",
    "Java, Web Development, HTML, CSS",
    "Python, Machine Learning, Data Analysis",
    "JavaScript, HTML, CSS, React",
    "SQL, Database Management, Python",
    "Project Management, Communication"
]

conn = sqlite3.connect(DATABASE)

try:
    with conn:
        # Add employees without overwriting existing records
        employees = df[["employee_id", "employee_name"]].drop_duplicates(
            subset=["employee_id"]
        )

        for i, row in enumerate(employees.itertuples(index=False)):
            conn.execute("""
                INSERT OR IGNORE INTO employees
                (employee_id, employee_name, skills,
                 daily_capacity_hours, weekly_capacity_hours,
                 working_days, active)
                VALUES (?, ?, ?, 8, 40, 5, 1)
            """, (
                row.employee_id,
                row.employee_name,
                skill_sets[i % len(skill_sets)]
            ))

        # Add tasks without overwriting existing records
        tasks = df.drop_duplicates(subset=["task_id"])

        for i, row in enumerate(tasks.itertuples(index=False)):
            deadline = (
                date.today() + timedelta(days=int(row.deadline_days))
            ).isoformat()

            conn.execute("""
                INSERT OR IGNORE INTO tasks
                (task_id, task_name, description, priority,
                 estimated_hours, deadline_date, status, required_skills)
                VALUES (?, ?, ?, ?, ?, ?, 'Unassigned', ?)
            """, (
                row.task_id,
                row.task_name,
                "Demonstration task for workforce management.",
                int(row.task_priority),
                float(row.estimated_hours),
                deadline,
                skill_sets[i % len(skill_sets)]
            ))

        employee_count = conn.execute(
            "SELECT COUNT(*) FROM employees"
        ).fetchone()[0]

        task_count = conn.execute(
            "SELECT COUNT(*) FROM tasks"
        ).fetchone()[0]

        print("DATABASE POPULATION RESULTS")
        print("---------------------------")
        print("Employees:", employee_count)
        print("Tasks:", task_count)

        if employee_count != 200 or task_count != 200:
            raise ValueError(
                "Expected exactly 200 employees and 200 tasks. "
                "The transaction will be rolled back."
            )

    print("\nSUCCESS: 200 employees and 200 tasks are registered.")

except Exception:
    print("\nPopulation failed. Database changes were rolled back.")
    raise

finally:
    conn.close()
