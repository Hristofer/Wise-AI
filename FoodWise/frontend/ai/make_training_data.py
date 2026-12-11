# FoodWise AI: creates example situations for the Decision Tree Classifier.
#
# These 600 examples are synthetic. They help us demonstrate and test the classifier
# until the application has enough real household shortage examples.
# Run from the frontend folder with: python -m ai.make_training_data

from pathlib import Path

import numpy as np
import pandas as pd

TRAINING_FILE = Path(__file__).parent / "training_data" / "shortage_risk_examples.csv"
RANDOM_SEED = 42
NUMBER_OF_EXAMPLES = 600


def label_for(quantity_left, minimum_stock):
    """Give the example a risk label based on the quantity left after one week."""
    if quantity_left < 0:
        return "HIGH"
    if quantity_left < minimum_stock:
        return "MEDIUM"
    return "LOW"


def make_examples():
    random = np.random.default_rng(RANDOM_SEED)
    rows = []

    for _ in range(NUMBER_OF_EXAMPLES):
        # The values represent household quantities such as litres, kg or pieces.
        average_consumption = round(float(random.uniform(0.2, 5.0)), 2)
        predicted_demand = round(average_consumption * random.uniform(0.8, 1.2), 2)
        minimum_stock = round(float(random.uniform(0.2, 2.0)), 2)
        current_stock = round(float(random.uniform(0, 12)), 2)
        incoming_purchases = 0.0
        if random.random() < 0.2:
            incoming_purchases = round(float(random.uniform(0.1, 2.0)), 2)

        # Real use can be a little higher or lower than the prediction.
        real_demand = predicted_demand * random.uniform(0.85, 1.15)
        quantity_left = current_stock + incoming_purchases - real_demand

        rows.append({
            "current_stock": current_stock,
            "predicted_demand": predicted_demand,
            "average_consumption": average_consumption,
            "minimum_stock": minimum_stock,
            "incoming_purchases": incoming_purchases,
            "stock_after_week": round(current_stock + incoming_purchases - predicted_demand, 2),
            "risk": label_for(quantity_left, minimum_stock),
        })

    return pd.DataFrame(rows)


if __name__ == "__main__":
    examples = make_examples()
    TRAINING_FILE.parent.mkdir(exist_ok=True)
    examples.to_csv(TRAINING_FILE, index=False)
    print("Saved", len(examples), "synthetic examples in", TRAINING_FILE)
    print(examples["risk"].value_counts().to_string())
