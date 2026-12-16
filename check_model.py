
import joblib

model = joblib.load("random_forest_model.pkl")

print("MODEL FEATURES:")
print(model.feature_names_in_)

print("\nMODEL CLASSES:")
print(model.classes_)

print("\nMODEL READY!")
