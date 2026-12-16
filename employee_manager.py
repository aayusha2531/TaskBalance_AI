
import sqlite3

DATABASE_NAME = "taskbalance.db"


def add_employee(employee_id, employee_name, skills,
                 daily_capacity=8, weekly_capacity=40,
                 working_days=5):

    with sqlite3.connect(DATABASE_NAME) as conn:
        conn.execute("""
            INSERT INTO employees (
                employee_id, employee_name, skills,
                daily_capacity_hours, weekly_capacity_hours,
                working_days
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            employee_id, employee_name, skills,
            daily_capacity, weekly_capacity, working_days
        ))

    print(f"Employee {employee_name} added successfully!")


def get_employees():
    with sqlite3.connect(DATABASE_NAME) as conn:
        conn.row_factory = sqlite3.Row
        employees = conn.execute(
            "SELECT * FROM employees"
        ).fetchall()

    return [dict(employee) for employee in employees]


def update_employee(employee_id, employee_name, skills,
                    daily_capacity, weekly_capacity,
                    working_days):

    with sqlite3.connect(DATABASE_NAME) as conn:
        cursor = conn.execute("""
            UPDATE employees
            SET employee_name = ?,
                skills = ?,
                daily_capacity_hours = ?,
                weekly_capacity_hours = ?,
                working_days = ?
            WHERE employee_id = ?
        """, (
            employee_name, skills, daily_capacity,
            weekly_capacity, working_days, employee_id
        ))

    if cursor.rowcount:
        print("Employee updated successfully!")
    else:
        print("Employee not found.")


def delete_employee(employee_id):
    with sqlite3.connect(DATABASE_NAME) as conn:
        cursor = conn.execute(
            "DELETE FROM employees WHERE employee_id = ?",
            (employee_id,)
        )

    if cursor.rowcount:
        print("Employee deleted successfully!")
    else:
        print("Employee not found.")


if __name__ == "__main__":
    print("EMPLOYEE MANAGEMENT MODULE READY")
