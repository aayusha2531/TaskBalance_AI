
import sqlite3

DATABASE_NAME = "taskbalance.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_NAME)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():

    connection = get_connection()
    cursor = connection.cursor()

    # 1. EMPLOYEE TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            employee_id TEXT PRIMARY KEY,
            employee_name TEXT NOT NULL,
            skills TEXT,
            daily_capacity_hours REAL NOT NULL DEFAULT 8,
            weekly_capacity_hours REAL NOT NULL DEFAULT 40,
            working_days INTEGER NOT NULL DEFAULT 5,
            active INTEGER NOT NULL DEFAULT 1
        )
    """)

    # 2. TASK TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            task_id TEXT PRIMARY KEY,
            task_name TEXT NOT NULL,
            description TEXT,
            priority INTEGER NOT NULL,
            estimated_hours REAL NOT NULL,
            deadline_date TEXT,
            status TEXT NOT NULL DEFAULT 'Unassigned',
            required_skills TEXT
        )
    """)

    # Add required_skills to existing databases if missing
    task_columns = [
        column[1]
        for column in cursor.execute(
            "PRAGMA table_info(tasks)"
        ).fetchall()
    ]

    if "required_skills" not in task_columns:
        cursor.execute("""
            ALTER TABLE tasks
            ADD COLUMN required_skills TEXT
        """)

    # 3. DAILY ASSIGNMENT TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assignments (
            assignment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT NOT NULL,
            employee_id TEXT NOT NULL,
            work_date TEXT NOT NULL,
            week_start TEXT NOT NULL,
            allocated_hours REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'Active',
            assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (task_id)
                REFERENCES tasks(task_id),

            FOREIGN KEY (employee_id)
                REFERENCES employees(employee_id),

            CHECK (allocated_hours > 0)
        )
    """)

    # 4. AI PREDICTION HISTORY
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS prediction_history (
            prediction_id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT,
            employee_id TEXT,
            predicted_result INTEGER,
            on_time_probability REAL,
            prediction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

        # Add feature snapshot columns to existing prediction history
    prediction_columns = [
        column[1]
        for column in cursor.execute(
            "PRAGMA table_info(prediction_history)"
        ).fetchall()
    ]

    feature_columns = {
        "skill_match": "REAL",
        "task_priority": "REAL",
        "current_workload": "REAL",
        "available_hours": "REAL",
        "estimated_hours": "REAL",
        "deadline_days": "REAL"
    }

    for column_name, column_type in feature_columns.items():
        if column_name not in prediction_columns:
            cursor.execute(f"""
                ALTER TABLE prediction_history
                ADD COLUMN {column_name} {column_type}
            """)

    # 5. ACTUAL TASK OUTCOMES
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS task_outcomes (
            task_id TEXT NOT NULL,
            employee_id TEXT NOT NULL,
            actual_outcome TEXT NOT NULL,
            actual_completion_date TEXT,
            outcome_recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (task_id, employee_id)
        )
    """)

    # 6. DATABASE INDEXES
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_assignment_employee_date
        ON assignments(employee_id, work_date)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_assignment_week
        ON assignments(employee_id, week_start)
    """)

    connection.commit()
    connection.close()

    print("===================================")
    print("TASKBALANCE AI DATABASE")
    print("===================================")
    print("Employees table: Created")
    print("Tasks table: Created")
    print("Daily assignments table: Created")
    print("Prediction history: Created")
    print("Task outcomes table: Created")
    print("Database initialized successfully!")


if __name__ == "__main__":
    init_db()
