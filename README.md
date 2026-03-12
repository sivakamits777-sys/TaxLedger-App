# App Migration Guide: 10xLedger and Data

This folder contains the complete Migration Package for moving your application to a new computer. All active project files have been gathered here, while specific machine-dependent files (like the old `venv` and cached python files `__pycache__`) have been excluded to ensure a smooth transition.

## Prerequisites
Before running the app on a new computer, ensure you have the following installed:
1. **Python 3.9+** (Make sure to check "Add Python to PATH" during installation)
2. **Git** (optional, if you plan to version control)

## Setup Instructions (Windows)
We have made it extremely simple to perform the setup. You just need to run the newly created `start.bat` script!

1. Move this entire folder (`App_Migration_Package`) to your desired location on the new computer.
2. Double-click the `start.bat` file.

**What `start.bat` will do:**
- It will automatically create a new Python virtual environment (`venv`) specific to the new computer.
- It will activate the virtual environment and install all necessary dependencies using the included `requirements.txt`.
- Finally, it will start the 10xLedger FastAPI Server.

## Environment Variables and Credentials
If your app relied on environment variables located in a `.env` file (e.g. `PULSE_API_KEY`, `GOOGLE_CLOUD_PROJECT`), or a Google Cloud service account key (`service_account_credentials.json`), ensure those are placed in the correct directories inside `tax_ledger_app` (such as `tax_ledger_app/CLASSIFIER/`) or set them globally on the new system.
Since `.env` was generally located in your `tax_ledger_app/CLASSIFIER` or similar configuration folders based on the codebase, we've carried it over if it exists.

## Running the app in the future:
You can continue to use `start.bat` every time you want to run the server. It will detect the `venv` and skip the installation process, taking you straight to running the server.

You can also run it manually from Command Prompt or PowerShell:
```cmd
cd tax_ledger_app
..\venv\Scripts\activate
python main.py
```
