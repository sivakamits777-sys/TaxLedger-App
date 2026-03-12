import os
import base64
import re
import json
import datetime
import io
from pypdf import PdfReader, PdfWriter
import mimetypes
from config import DOCUMENTS_DIR, EXTRACTIONS_DIR

# Global cache for processed files (optional for local mode)
PROCESSED_CACHE = set()

def is_processed(file_id, source):
    """Checks if a file has been processed (local cache)."""
    return file_id in PROCESSED_CACHE

def mark_processed(file_id, source):
    """Marks a file as processed in the cache."""
    PROCESSED_CACHE.add(file_id)

def get_safe_filename(filename):
    """Sanitizes filename."""
    return re.sub(r'[^\w\.-]', '_', filename)

def attempt_pdf_decryption(file_bytes, filename):
    """
    Attempts to decrypt a PDF file using passwords (if any provided).
    Returns (decrypted_bytes, success_boolean).
    """
    if not filename.lower().endswith('.pdf'):
        return file_bytes, False

    # Placeholder/Simplified for now as user didn't specify passwords
    return file_bytes, False

def classify_document(file_bytes, filename, mime_type):
    """Classifies document based on content or filename."""
    name_lower = filename.lower()
    if 'bank' in name_lower or 'statement' in name_lower:
        return 'Bank Statement'
    if 'receipt' in name_lower or 'reciept' in name_lower:
        return 'Expense Receipts'
    if 'invoice' in name_lower:
        return 'Invoice'
    if 'pay' in name_lower or 'slip' in name_lower:
        return 'Payroll Slip'
    return 'Unknown'

def process_and_store_locally(file_bytes, filename, mime_type, category=None):
    """
    High-level coordination for local processing:
    1. Classify (if not provided)
    2. Extract Details (AI)
    3. Store locally
    """
    from extract import extract_document_details
    from storage import save_to_local_storage
    
    safe_name = get_safe_filename(filename)
    
    # 1. Classify
    if not category or category == 'Unknown':
        # Simple classification first
        temp_category = classify_document(file_bytes, safe_name, mime_type)
        # We can also use AI to refine classification later if needed
        category = temp_category if temp_category != 'Unknown' else 'Invoice'

    print(f"  Processing {safe_name} as '{category}'...")

    # 2. Extraction
    try:
        extraction_data, _ = extract_document_details(
            file_bytes, mime_type, category, safe_name
        )
        
        if not extraction_data or "error" in extraction_data:
            print(f"  [EXTRACTION FAILED] for {safe_name}.")
            return None

        # 3. Store Locally
        doc_path, json_path = save_to_local_storage(
            file_bytes, extraction_data, category, safe_name
        )
        
        return doc_path
        
    except Exception as e:
        print(f"  Error in local processing loop for {safe_name}: {e}")
        return None

