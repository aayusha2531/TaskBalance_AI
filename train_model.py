
import sqlite3
import pandas as pd
import joblib

from sklearn.model_selection import (
    train_test_split,
    StratifiedKFold,
    GridSearchCV,
    cross_val_score
)

from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    balanced_accuracy_score
)

print("TASKBALANCE AI - MODEL TRAINING AND EVALUATION")

DATABASE_NAME = "taskbalance.db"

FEATURES = [
    "skill_match",
    "task_priority",
    "current_workload",
    "available_hours",
    "estimated_hours",
    "deadline_days"
]

# 1. Load original dataset
data = pd.read_csv("data/tasks.csv", sep="\t")

data = data[FEATURES + ["completed_on_time"]].copy()

# 2. Load actual employee outcomes from SQLite
with sqlite3.connect(DATABASE_NAME) as conn:

    table_exists = conn.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name = 'task_training_examples'
    """).fetchone()

    if table_exists:
        actual_data = pd.read_sql_query("""
            SELECT
                skill_match,
                task_priority,
                current_workload,
                available_hours,
                estimated_hours,
                deadline_days,
                completed_on_time
            FROM task_training_examples
        """, conn)
    else:
        actual_data = pd.DataFrame(columns=FEATURES + [
            "completed_on_time"
        ])

print("\nDATASET INFORMATION")
print("-------------------")
print("Original records:", len(data))
print("Actual outcome records:", len(actual_data))

# 3. Combine original and actual records
if not actual_data.empty:
    data = pd.concat(
        [data, actual_data],
        ignore_index=True
    )

# 4. Clean and validate dataset
for column in FEATURES + ["completed_on_time"]:
    data[column] = pd.to_numeric(
        data[column],
        errors="coerce"
    )

data = data.dropna(
    subset=FEATURES + ["completed_on_time"]
)

data["completed_on_time"] = (
    data["completed_on_time"].astype(int)
)

data = data[
    data["completed_on_time"].isin([0, 1])
]

X = data[FEATURES]
y = data["completed_on_time"]

print("\nFINAL TRAINING DATA")
print("-------------------")
print("Total records:", len(data))
print("Original records:", 200)
print("Actual outcome records included:", len(actual_data))

print("\nOutcome distribution:")
print(y.value_counts().sort_index())

if y.nunique() != 2:
    raise ValueError(
        "Training requires both outcome classes: "
        "Delayed (0) and On Time (1)."
    )

if y.value_counts().min() < 5:
    raise ValueError(
        "At least five records per outcome class are required "
        "for stratified 5-fold cross-validation."
    )

print("\nON-TIME RATE BY SKILL MATCH")
print(
    data.groupby("skill_match")["completed_on_time"]
    .agg(["count", "mean"])
)

# 5. Split dataset
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

print("\nTRAINING RECORDS:", len(X_train))
print("TESTING RECORDS:", len(X_test))

# 6. Cross-validation setup
cv = StratifiedKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)

dummy_model = DummyClassifier(
    strategy="most_frequent"
)

logistic_model = LogisticRegression(
    max_iter=1000
)

base_rf_model = RandomForestClassifier(
    random_state=42,
    class_weight="balanced"
)

print("\n5-FOLD CROSS-VALIDATION")
print("-----------------------")

for name, current_model in [
    ("Dummy Classifier", dummy_model),
    ("Logistic Regression", logistic_model),
    ("Random Forest", base_rf_model)
]:
    scores = cross_val_score(
        current_model,
        X_train,
        y_train,
        cv=cv,
        scoring="accuracy"
    )

    print(
        f"{name}: {scores.mean():.4f} "
        f"(+/- {scores.std():.4f})"
    )

# 7. Random Forest hyperparameter tuning
parameter_grid = {
    "n_estimators": [100, 200, 300],
    "max_depth": [None, 5, 10],
    "min_samples_split": [2, 5],
    "min_samples_leaf": [1, 2]
}

grid_search = GridSearchCV(
    estimator=base_rf_model,
    param_grid=parameter_grid,
    cv=cv,
    scoring="accuracy",
    n_jobs=-1
)

grid_search.fit(X_train, y_train)

candidate_model = grid_search.best_estimator_

print("\nBEST RANDOM FOREST PARAMETERS")
print("-----------------------------")
print(grid_search.best_params_)
print(
    "Best CV accuracy:",
    round(grid_search.best_score_, 4)
)

# 8. Evaluate candidate model
dummy_model.fit(X_train, y_train)
logistic_model.fit(X_train, y_train)

dummy_predictions = dummy_model.predict(X_test)
logistic_predictions = logistic_model.predict(X_test)
rf_predictions = candidate_model.predict(X_test)

print("\nFINAL MODEL COMPARISON")
print("----------------------")

for name, predictions in [
    ("Dummy Classifier", dummy_predictions),
    ("Logistic Regression", logistic_predictions),
    ("Random Forest", rf_predictions)
]:
    print(f"\n{name}")
    print(
        "Accuracy:",
        round(accuracy_score(y_test, predictions), 4)
    )
    print(
        "Balanced Accuracy:",
        round(
            balanced_accuracy_score(y_test, predictions),
            4
        )
    )

print("\nRANDOM FOREST EVALUATION")
print("------------------------")

print(classification_report(
    y_test,
    rf_predictions,
    labels=[0, 1],
    target_names=["Delayed", "On Time"],
    zero_division=0
))

print("Confusion Matrix:")
print(confusion_matrix(
    y_test,
    rf_predictions,
    labels=[0, 1]
))

# 9. Feature importance
importance = pd.DataFrame({
    "Feature": FEATURES,
    "Importance": candidate_model.feature_importances_
})

importance = importance.sort_values(
    by="Importance",
    ascending=False
)

print("\nFEATURE IMPORTANCE")
print("------------------")
print(importance.to_string(index=False))

# 10. Save candidate model separately
joblib.dump(
    candidate_model,
    "random_forest_model_candidate.pkl"
)

print("\nCandidate model saved successfully!")
print(
    "Review the evaluation before replacing "
    "the existing working model."
)
