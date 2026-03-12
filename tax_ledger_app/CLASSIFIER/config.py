import os
from dotenv import load_dotenv

# Load environment variables once for the entire project
# Load environment variables relative to this config file
env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(env_path)

def get_env_var(name, default=None, required=False):
    """Fetches an environment variable and strips whitespace."""
    value = os.environ.get(name, default)
    if value:
        value = value.strip()
    if required and not value:
        print(f"CRITICAL ERROR: Environment variable '{name}' is missing or empty.")
    return value

# Pre-load common variables for Vertex AI and OCR
PULSE_API_KEY = get_env_var('PULSE_API_KEY')
GOOGLE_CLOUD_PROJECT = get_env_var('GOOGLE_CLOUD_PROJECT')
GOOGLE_CLOUD_LOCATION = get_env_var('GOOGLE_CLOUD_LOCATION', 'us-central1')
SERVICE_ACCOUNT_FILE = os.getenv("SERVICE_ACCOUNT_FILE", "service_account_credentials.json")
# If it's a relative path, make it absolute relative to this config file
if not os.path.isabs(SERVICE_ACCOUNT_FILE):
    SERVICE_ACCOUNT_FILE = os.path.join(os.path.dirname(__file__), SERVICE_ACCOUNT_FILE)
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash-002")

# Local Storage Configuration (Absolute paths relative to this directory)
# We go up one level from CLASSIFIER to tax_ledger_app
PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))
LOCAL_STORAGE_BASE = os.path.join(PROJECT_ROOT, 'local_storage')
DOCUMENTS_DIR = os.path.join(LOCAL_STORAGE_BASE, 'documents')
EXTRACTIONS_DIR = os.path.join(LOCAL_STORAGE_BASE, 'extracted_data')

# Ensure local storage directories exist
for directory in [LOCAL_STORAGE_BASE, DOCUMENTS_DIR, EXTRACTIONS_DIR]:
    if not os.path.exists(directory):
        os.makedirs(directory)

def print_diagnostics():
    """Prints status of loaded configuration."""
    print("--- Configuration Diagnostics ---")
    print(f"PULSE_API_KEY: {'[SET]' if PULSE_API_KEY else '[MISSING]'}")
    print(f"GOOGLE_CLOUD_PROJECT: {GOOGLE_CLOUD_PROJECT}")
    print(f"SERVICE_ACCOUNT_FILE: {SERVICE_ACCOUNT_FILE}")
    print(f"GEMINI_MODEL: {GEMINI_MODEL}")
    print(f"LOCAL_STORAGE_BASE: {LOCAL_STORAGE_BASE}")
    
    if SERVICE_ACCOUNT_FILE:
        abs_path = os.path.abspath(SERVICE_ACCOUNT_FILE)
        print(f"Full path to Service Account Key: {abs_path}")
        if os.path.exists(abs_path):
            print("  [SUCCESS] Service account file exists.")
        else:
            print("  [ERROR] Service account file NOT FOUND at this path.")
    
    print("---------------------------------")


