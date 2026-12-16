
import sqlite3

DATABASE_NAME = "taskbalance.db"


def add_task(task_id, task_name, description, priority,
             estimated_hours, deadline_date):

    with sqlite3.connect(DATABASE_NAME) as conn:
        conn.execute("""
            INSERT INTO tasks (
                task_id, task_name, description,
                priority, estimated_hours, deadline_date
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            task_id, task_name, description,
            priority, estimated_hours, deadline_date
        ))

    print(f"Task '{task_name}' added successfully!")


def get_tasks():
    with sqlite3.connect(DATABASE_NAME) as conn:
        conn.row_factory = sqlite3.Row
        tasks = conn.execute(
            "SELECT * FROM tasks ORDER BY deadline_date"
        ).fetchall()

    return [dict(task) for task in tasks]


def update_task(task_id, task_name, description, priority,
                estimated_hours, deadline_date, status):

    with sqlite3.connect(DATABASE_NAME) as conn:
        cursor = conn.execute("""
            UPDATE tasks
            SET task_name = ?,
                description = ?,
                priority = ?,
                estimated_hours = ?,
                deadline_date = ?,
                status = ?
            WHERE task_id = ?
        """, (
            task_name, description, priority,
            estimated_hours, deadline_date, status, task_id
        ))

    if cursor.rowcount:
        print("Task updated successfully!")
    else:
        print("Task not found.")


def delete_task(task_id):
    with sqlite3.connect(DATABASE_NAME) as conn:
        cursor = conn.execute(
            "DELETE FROM tasks WHERE task_id = ?",
            (task_id,)
        )

    if cursor.rowcount:
        print("Task deleted successfully!")
    else:
        print("Task not found.")


if __name__ == "__main__":
    print("TASK MANAGEMENT MODULE READY")
