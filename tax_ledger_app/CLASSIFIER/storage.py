import os
import json
import datetime
import shutil
from config import DOCUMENTS_DIR, EXTRACTIONS_DIR

# Maps category names to a consistent filename for the consolidated JSON
CATEGORY_FILE_MAP = {
    "bank statement":       "bank_statements.json",
    "credit card statement":"credit_card_statements.json",
    "invoice":              "invoices.json",
    "expense receipts":     "expense_receipts.json",
    "payroll slip":         "payroll_slips.json",
}

def get_category_json_filename(category):
    """Returns the consolidated JSON filename for a given category."""
    key = category.lower().strip()
    return CATEGORY_FILE_MAP.get(key, f"{key.replace(' ', '_')}.json")


def save_to_local_storage(file_bytes, extraction_data, category, filename):
    """
    Saves original document to DOCUMENTS_DIR/<category>/ and
    appends extracted data to a single consolidated JSON file in EXTRACTIONS_DIR.
    """
    try:
        safe_category = category.replace(' ', '_').lower()

        # --- Save original document ---
        doc_category_dir = os.path.join(DOCUMENTS_DIR, safe_category)
        os.makedirs(doc_category_dir, exist_ok=True)
        doc_path = os.path.join(doc_category_dir, filename)
        with open(doc_path, 'wb') as f:
            f.write(file_bytes)

        # --- Append to consolidated category JSON ---
        json_filename = get_category_json_filename(category)
        json_path = os.path.join(EXTRACTIONS_DIR, json_filename)

        # Load existing records if file exists
        if os.path.exists(json_path):
            with open(json_path, 'r', encoding='utf-8') as f:
                existing = json.load(f)
        else:
            existing = []

        # Build new record
        new_record = {
            "metadata": {
                "filename": filename,
                "category": category,
                "processed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "doc_path": doc_path
            },
            "extraction": extraction_data
        }
        existing.append(new_record)

        # Write back
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(existing, f, indent=4, ensure_ascii=False)

        print(f"[STORAGE] Saved document: {doc_path}")
        print(f"[STORAGE] Appended extraction to: {json_path}")
        return doc_path, json_path

    except Exception as e:
        print(f"[STORAGE ERROR] {e}")
        return None, None

