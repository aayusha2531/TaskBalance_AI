
import random
import pandas as pd
from pathlib import Path

# Reproducible synthetic dataset
random.seed(42)

# 200 fictional employee names
first_names = [
    "James", "John", "Robert", "Michael", "William",
    "David", "Richard", "Joseph", "Thomas", "Charles",
    "Daniel", "Matthew", "Anthony", "Mark", "Steven",
    "Mary", "Patricia", "Jennifer", "Linda", "Elizabeth",
    "Barbara", "Susan", "Jessica", "Sarah", "Karen",
    "Lisa", "Nancy", "Betty", "Margaret", "Sandra",
    "Ashley", "Kimberly", "Emily", "Donna", "Michelle",
    "Amanda", "Melissa", "Deborah", "Stephanie", "Rebecca"
]

last_names = [
    "Smith", "Johnson", "Williams", "Brown", "Jones",
    "Garcia", "Miller", "Davis", "Rodriguez", "Martinez",
    "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin",
    "Lee", "Perez", "Thompson", "White", "Harris",
    "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson",
    "Walker", "Young", "Allen", "King", "Wright",
    "Scott", "Torres", "Nguyen", "Hill", "Flores"
]

employees = []
for i in range(200):
    employees.append({
        "employee_id": f"E{i + 1:03d}",
        "employee_name": (
            f"{first_names[i % len(first_names)]} "
            f"{last_names[(i // len(first_names) + i) % len(last_names)]}"
        )
    })

# 200 realistic workplace tasks
task_names = [
    "Website Development", "Data Analysis", "Customer Support",
    "Database Management", "Software Testing", "Market Research",
    "Financial Reporting", "Inventory Management",
    "Project Documentation", "Mobile App Development",
    "Network Maintenance", "Business Analysis",
    "Quality Assurance", "Sales Reporting",
    "Employee Training", "System Administration",
    "Content Development", "Product Design",
    "Cybersecurity Review", "Performance Evaluation",
    "Customer Feedback Analysis", "Cloud Migration",
    "Application Maintenance", "Data Visualization",
    "Process Improvement", "IT Support",
    "Budget Planning", "Risk Assessment",
    "Digital Marketing", "Report Automation"
]

tasks = [
    {
        "task_id": f"T{i + 1:03d}",
        "task_name": task_names[i % len(task_names)] + f" - Project {i + 1:03d}"
    }
    for i in range(200)
]

# Generate 200 employee-task assignments
records = []

for i in range(200):
    skill_match = random.randint(1, 5)
    task_priority = random.randint(1, 5)
    current_workload = random.randint(1, 10)
    available_hours = random.randint(5, 40)
    estimated_hours = random.randint(2, 24)
    deadline_days = random.randint(0, 30)

    # Transparent synthetic outcome-generation rule
    # Transparent synthetic outcome-generation rule
    # Synthetic outcome-generation rule
    capacity_ratio = available_hours / max(estimated_hours, 1)

    deadline_pressure = estimated_hours / max(deadline_days, 1)

    score = (
       0.30 * (skill_match / 5)
       + 0.30 * min(capacity_ratio, 2) / 2
       + 0.20 * (1 - current_workload / 10)
       + 0.20 * (1 / (1 + deadline_pressure))
    )

    # Convert score into a probability
    probability = 1 / (1 + pow(2.71828, -8 * (score - 0.5)))

    completed_on_time = int(random.random() < probability)

    # Controlled randomness prevents perfectly predictable labels
    probability = 1 / (1 + pow(2.71828, -8 * (score - 0.5)))
    completed_on_time = int(random.random() < probability)

    records.append({
        "task_id": tasks[i]["task_id"],
        "task_name": tasks[i]["task_name"],
        "employee_id": employees[i]["employee_id"],
        "employee_name": employees[i]["employee_name"],
        "skill_match": skill_match,
        "task_priority": task_priority,
        "current_workload": current_workload,
        "available_hours": available_hours,
        "estimated_hours": estimated_hours,
        "deadline_days": deadline_days,
        "completed_on_time": completed_on_time
    })

# Save dataset
output_path = Path("data/tasks.csv")
output_path.parent.mkdir(parents=True, exist_ok=True)

df = pd.DataFrame(records)
df.to_csv(output_path, sep="\t", index=False)

print("TASKBALANCE AI - SYNTHETIC DATASET")
print("---------------------------------")
print("Employees:", len(employees))
print("Tasks:", len(tasks))
print("Records:", len(df))
print("\nOutcome distribution:")
print(df["completed_on_time"].value_counts().sort_index())
print("\nDataset saved to:", output_path)
print("\nDataset shape:", df.shape)
print("\nFirst five records:")
print(df.head().to_string(index=False))
