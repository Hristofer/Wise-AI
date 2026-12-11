# FoodWise AI — Your Smart Kitchen Assistant

FoodWise AI is a local household grocery management application for personal and household grocery management. It helps you track groceries, forecast consumption, create a shopping list and reduce food waste.

## Run in VS Code

Use Python 3.10 or newer (Python 3.11 or 3.12 is a good choice). VS Code should have the Microsoft Python extension installed.

1. Extract the ZIP file.
2. Open the `FoodWise` folder in Visual Studio Code.
3. Open **Terminal → New Terminal**.
4. Create a virtual environment:

   ```bash
   python -m venv .venv
   ```

5. Activate it:

   **Windows PowerShell**
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   **macOS / Linux**
   ```bash
   source .venv/bin/activate
   ```

6. Install the packages:

   ```bash
   pip install -r requirements.txt
   ```

7. Start the app from the project root:

   ```bash
   python frontend/app.py
   ```

8. Open **http://127.0.0.1:5000** in your browser.

For Windows, after the first setup you can also double-click `run.bat`. It creates the virtual environment if needed, installs the requirements and starts the app. In VS Code, you can select the `.venv` Python interpreter and use the **Run FoodWise AI** launch configuration.

The SQLite database is created automatically at `database/foodwise.db` the first time the application starts. Example products and four weeks of example consumption are inserted on first launch so the AI forecast can be demonstrated. You can delete or edit these example products.

## Main features

- **Dashboard:** product count, expiry reminders, estimated grocery value and forecast preview.
- **My Kitchen:** add, edit, search and delete household groceries. Use the minus button on a product card to record weekly consumption. Add one entry for each week to build its history.
- **AI Forecast:** Linear Regression predicts seven-day consumption; a Decision Tree Classifier estimates LOW, MEDIUM or HIGH shortage risk.
- **Shopping List:** add items manually or generate recommendations from the forecast.
- **Food Waste:** find products that are expiring or already expired.
- **Meal Planner:** locally stored recipes are matched against ingredients in your kitchen.

## AI explanation

### Linear Regression

The existing forecasting model uses the week number as the input and the amount consumed in that week as the output. It fits a straight line to the available weekly history and estimates the next week. FoodWise requires at least three weeks of valid history. With only a few weeks, this is a simple estimate and should not be treated as a guaranteed prediction.

### Decision Tree Classifier

The existing Decision Tree model looks at current quantity, predicted consumption, average consumption and the amount expected to remain. It classifies the risk as LOW, MEDIUM or HIGH. Its training CSV contains synthetic examples, not real household measurements. The confidence score is model confidence, not a guarantee of accuracy.

### How the parts connect

The Flask app reads product and consumption data from SQLite, converts it to the data format expected by the existing AI modules in `frontend/ai/`, and returns the forecast through `/api/forecast` and `/api/state`. The JavaScript displays the returned data in the browser.

## Local data and privacy

- The application uses SQLite stored on this computer.
- No cloud database, hosted backend, login provider or external API is required.
- The interface assets are stored in the project.
- The app listens only on `127.0.0.1`.
- Once Python packages are installed, normal application use does not require internet access.

## Project structure

```text
FoodWise/
├── backend/                 # Small compatibility launcher and notes
├── database/                # Local SQLite database is created here
├── frontend/
│   ├── ai/                  # Reused Linear Regression and Decision Tree code
│   ├── static/
│   │   ├── js/              # FoodWise browser interactions
│   │   └── style.css        # FoodWise visual design
│   ├── templates/           # Main HTML page
│   └── app.py               # Local Flask app and API routes
├── requirements.txt
└── README.md
```

## Reset the demo database

Stop the app, then delete `database/foodwise.db`. Start the app again and the example database will be created automatically. This deletes the local products and changes you have made.

## Tests

Run the AI tests from the `frontend` folder:

```bash
cd frontend
python -m pytest tests/test_ai.py -q
```
