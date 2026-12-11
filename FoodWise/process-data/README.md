# FoodWise AI — Household food management process

This folder describes the simple process supported by FoodWise AI.

1. A household member adds groceries to My Kitchen.
2. The application stores each product and its quantity, unit, price and expiration date in SQLite.
3. The household records weekly consumption. After at least three weeks, Linear Regression can estimate next week's consumption.
4. The Decision Tree Classifier uses the forecast and current quantity to estimate LOW, MEDIUM or HIGH shortage risk.
5. The Smart Shopping List can turn forecast results into suggested purchases.
6. The Food Waste page highlights products that are close to or past their expiration date.
7. The Meal Planner compares local recipes with the ingredients currently available.

All data is stored locally. No physical hardware or cloud service is needed.
