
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

# 1. Load dataset
data = pd.read_csv("data/tasks.csv", sep="\t")

# 2. Define features and target
features = [
    "skill_match",
    "task_priority",
    "current_workload",
    "available_hours",
    "estimated_hours",
    "deadline_days"
]

X = data[features]
y = data["completed_on_time"]

# 3. Split dataset
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

print("\nDATASET INFORMATION")
print("-------------------")
print("Total records:", len(data))
print("Training records:", len(X_train))
print("Testing records:", len(X_test))

print("\nTraining outcome distribution:")
print(y_train.value_counts().sort_index())

print("\nTesting outcome distribution:")
print(y_test.value_counts().sort_index())

# 4. Cross-validation setup
cv = StratifiedKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)

# 5. Compare baseline models using training data only
dummy_model = DummyClassifier(strategy="most_frequent")

logistic_model = LogisticRegression(
    max_iter=1000
)

base_rf_model = RandomForestClassifier(
    random_state=42,
    class_weight="balanced"
)

print("\n5-FOLD CROSS-VALIDATION ON TRAINING DATA")
print("----------------------------------------")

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

# 6. Hyperparameter tuning for Random Forest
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

model = grid_search.best_estimator_

print("\nBEST RANDOM FOREST PARAMETERS")
print("-----------------------------")
print(grid_search.best_params_)
print(
    "Best CV accuracy:",
    round(grid_search.best_score_, 4)
)

# 7. Fit comparison models
dummy_model.fit(X_train, y_train)
logistic_model.fit(X_train, y_train)

# 8. Evaluate all models on the same test set
dummy_predictions = dummy_model.predict(X_test)
logistic_predictions = logistic_model.predict(X_test)
rf_predictions = model.predict(X_test)

print("\nFINAL MODEL COMPARISON")
print("----------------------")

for name, predictions in [
    ("Dummy Classifier", dummy_predictions),
    ("Logistic Regression", logistic_predictions),
    ("Random Forest", rf_predictions)
]:
    accuracy = accuracy_score(y_test, predictions)
    balanced_accuracy = balanced_accuracy_score(
        y_test, predictions
    )

    print(f"\n{name}")
    print(f"Accuracy: {accuracy:.4f}")
    print(f"Balanced Accuracy: {balanced_accuracy:.4f}")

# 9. Detailed Random Forest evaluation
accuracy = accuracy_score(y_test, rf_predictions)

balanced_accuracy = balanced_accuracy_score(
    y_test, rf_predictions
)

print("\nRANDOM FOREST EVALUATION")
print("------------------------")
print(f"Accuracy: {accuracy:.4f}")
print(f"Balanced Accuracy: {balanced_accuracy:.4f}")

print("\nClassification Report:")
print(classification_report(
    y_test,
    rf_predictions,
    labels=[0, 1],
    target_names=["Delayed", "On Time"],
    zero_division=0
))

print("\nConfusion Matrix:")
print(confusion_matrix(
    y_test,
    rf_predictions,
    labels=[0, 1]
))

# 10. Feature importance
importance = pd.DataFrame({
    "Feature": features,
    "Importance": model.feature_importances_
})

importance = importance.sort_values(
    by="Importance",
    ascending=False
)

print("\nFEATURE IMPORTANCE")
print("------------------")
print(importance.to_string(index=False))

# 11. Save trained Random Forest model
joblib.dump(model, "random_forest_model.pkl")

print("\nRandom Forest model saved successfully!")
