import os
import json
import re
import requests
from io import BytesIO
import vertexai
from vertexai.generative_models import GenerativeModel
from config import PULSE_API_KEY, GOOGLE_CLOUD_PROJECT, GOOGLE_CLOUD_LOCATION, SERVICE_ACCOUNT_FILE, GEMINI_MODEL

try:
    from pypdf import PdfReader, PdfWriter
    PYPDF_AVAILABLE = True
except ImportError:
    PYPDF_AVAILABLE = False

# Load document passwords from environment
_raw_passwords = os.getenv("DOCUMENT_PASSWORDS", "")
DOCUMENT_PASSWORDS = [p.strip() for p in _raw_passwords.split(',') if p.strip()]

# The company being audited — used to determine Expense vs Income direction
AUDIT_COMPANY = "Blue Commodities Consulting"

VALID_CATEGORIES = [
    "Bank Statement",
    "Invoice"
]

# Category-specific extraction schemas
SCHEMAS = {
    "Bank Statement": {
        "extraction_confidence": "0.0-1.0",
        "extraction_reason": "string",
        "Transactions": [
            {
                "bank_name": "string",
                "account_number": "string",
                "account_type": "string",
                "currency": "string",
                "branch": "string",
                "statement_date": "YYYY-MM-DD",
                "period_start_date": "YYYY-MM-DD",
                "period_end_date": "YYYY-MM-DD",
                "transaction_date": "YYYY-MM-DD",
                "value_date": "YYYY-MM-DD",
                "party_name": "string (the person, company, or entity involved. Extract this from description)",
                "description": "string (always output the full original transaction description unmodified)",
                "debit_amount": "string with currency, e.g. 100.00 AED",
                "credit_amount": "string with currency",
                "balance_amount": "string with currency"
            }
        ]
    },
    "Invoice": {
        "invoice_type": "Expense or Income",
        "extraction_confidence": "0.0-1.0",
        "extraction_reason": "string",
        "Transactions": [
            {
                "reference_number": "string",
                "invoice_date": "YYYY-MM-DD",
                "party_name": "string (vendor/supplier name)",
                "currency": "string",
                "period_start_date": "YYYY-MM-DD",
                "period_end_date": "YYYY-MM-DD",
                "line_description": "string",
                "unit_price": "string with currency",
                "quantity": "number",
                "debit_amount": "string with currency (0.00 if this is a credit invoice)",
                "credit_amount": "string with currency (0.00 if this is a debit invoice)"
            }
        ]
    }
}


def init_vertex_ai():
    """Initializes Vertex AI with project and location."""
    project = GOOGLE_CLOUD_PROJECT
    location = GOOGLE_CLOUD_LOCATION
    credentials_path = SERVICE_ACCOUNT_FILE

    if project:
        if credentials_path:
            abs_path = os.path.abspath(credentials_path)
            if os.path.exists(abs_path):
                os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = abs_path
        try:
            vertexai.init(project=project, location=location)
            return True
        except Exception as e:
            print(f"Vertex AI Init failed: {e}")
            return False
    return False


def unlock_pdf(file_bytes, filename):
    """
    Attempts to decrypt a password-protected PDF using known passwords.
    Returns the decrypted PDF bytes, or original bytes if not encrypted or not matched.
    """
    if not PYPDF_AVAILABLE or not filename.lower().endswith('.pdf'):
        return file_bytes

    try:
        reader = PdfReader(BytesIO(file_bytes))
        if not reader.is_encrypted:
            return file_bytes

        print(f"[INFO] PDF '{filename}' is encrypted. Attempting to unlock...")
        for password in DOCUMENT_PASSWORDS:
            try:
                result = reader.decrypt(password)
                if result:
                    print(f"[INFO] Successfully unlocked '{filename}'.")
                    writer = PdfWriter()
                    for page in reader.pages:
                        writer.add_page(page)
                    output = BytesIO()
                    writer.write(output)
                    return output.getvalue()
            except Exception:
                continue

        print(f"[WARN] Could not unlock '{filename}' with any known password.")
        return file_bytes
    except Exception as e:
        print(f"[WARN] PDF unlock error: {e}")
        return file_bytes


def extract_text_with_pulse(file_bytes, filename, mime_type):
    """
    Extracts raw text using Pulse OCR. Returns (text, confidence).
    Always unlocks PDFs before calling Pulse.
    """
    if not PULSE_API_KEY:
        print("[ERROR] PULSE_API_KEY not set.")
        return None, 0

    try:
        # Always unlock PDF first
        file_bytes = unlock_pdf(file_bytes, filename)

        print(f"[PULSE] Calling OCR for: {filename}")
        url = "https://api.runpulse.com/extract"
        headers = {"x-api-key": PULSE_API_KEY}
        files = {'file': (filename, file_bytes, mime_type)}

        response = requests.post(url, headers=headers, files=files, timeout=60)

        if response.status_code == 200:
            result = response.json()
            raw_text = result.get('markdown') or result.get('text') or ""
            confidence = float(result.get('confidence') or 0.95)
            print(f"[PULSE] OCR success for {filename}. Text length: {len(raw_text)}")
            return raw_text, confidence
        else:
            print(f"[PULSE ERROR] {response.status_code}: {response.text}")
            return None, 0
    except Exception as e:
        print(f"[PULSE ERROR] {e}")
        return None, 0


def classify_document_with_ai(pulse_text, filename):
    """
    Uses Gemini to classify the document from OCR text content.
    Returns 'Bank Statement', 'Invoice', or 'Others'.
    """
    if not init_vertex_ai():
        return "Others"

    try:
        model = GenerativeModel(GEMINI_MODEL)
        prompt = f"""You are a financial document classifier. Analyze the OCR TEXT below and classify the document into EXACTLY ONE of these categories:
- Bank Statement
- Invoice
- Others

Rules based on TEXT CONTENT (not filename):
- Use 'Bank Statement' ONLY if the text shows a bank account statement with transaction rows containing dates, descriptions, debit/credit amounts, and running balances, issued by a bank or financial institution.
- Use 'Invoice' for sales or purchase invoices, bills, and also for receipts (supermarket bills, restaurant receipts, taxi bills) that show a commercial transaction or expense.
- Use 'Others' for EVERYTHING ELSE: credit card statements, payroll slips, contracts, purchase orders, delivery notes, or any document that does not strictly qualify as a Bank Statement or Invoice.

FILENAME: {filename}
OCR TEXT (first 3000 chars):
{pulse_text[:3000]}

Return ONLY the category name (Bank Statement, Invoice, or Others), nothing else."""
        response = model.generate_content(prompt)
        result = response.text.strip().strip('*').strip()

        # Validate against known categories
        for cat in VALID_CATEGORIES:
            if cat.lower() in result.lower():
                print(f"[CLASSIFY] '{filename}' → {cat}")
                return cat

        print(f"[CLASSIFY] '{filename}' did not match Bank Statement or Invoice. Got: '{result}'. Classifying as Others.")
        return "Others"
    except Exception as e:
        print(f"[CLASSIFY ERROR] {e}")
        return "Others"


def audit_invoice(pulse_text, filename):
    """
    Runs the senior-auditor prompt against the invoice OCR text.
    Returns (invoice_type, party_name, representative_name) where:
      - invoice_type is 'Expense', 'Income', or 'Unknown'
      - party_name is derived from the audit parties_involved:
          - Income: Priority 1: client_buyer.representative, Priority 2: client_buyer.name
          - Expense: Priority 1: service_provider_seller.representative, Priority 2: service_provider_seller.name
      - representative_name is the extracted representative name if it is not a receipt.
    Falls back to ('Expense', 'unknown', None) on any error.
    """
    try:
        model = GenerativeModel(GEMINI_MODEL)
        prompt = f"""You are a senior financial auditor with more than 20 years of experience in auditing invoices, accounting verification, and financial compliance.

TASK
Analyze the invoice or receipt text provided below and determine whether it represents an EXPENSE or INCOME for the company "{AUDIT_COMPANY}".

STRICT DATA RULES
1. Use ONLY the information explicitly present in the invoice text.
2. Do NOT assume, infer, or hallucinate missing values.
3. If a value is not clearly available in the invoice text, return "unknown".
4. Extract values exactly as they appear in the invoice.
5. Numeric values should be converted into standard numeric format when possible.
6. If no line items are present, return an empty array [].
7. Do NOT generate or fabricate line items that are not clearly listed.

TRANSACTION CLASSIFICATION RULE
- If {AUDIT_COMPANY} issued the document and will receive payment → classify as **Income**.
- If {AUDIT_COMPANY} is NOT the issuer (seller/provider), and it is a receipt, retail bill, or purchase invoice → classify as **Expense**.
- In general, assume any document processed that is NOT an income invoice issued by {AUDIT_COMPANY} is an **Expense**.
- Only return **Unknown** if it is absolutely impossible to determine if it is a financial transaction.

LINE ITEM EXTRACTION RULES
- Extract every item listed in the invoice item table or description section.
- Preserve the description text as closely as possible to the original.
- If VAT or price is not mentioned for a line item, return "unknown".
- Do NOT summarize multiple line items unless the invoice itself groups them.

OUTPUT FORMAT
Return ONLY the following JSON structure — no markdown, no explanation:
{{
  "audit_analysis": {{
    "company_under_audit": "{AUDIT_COMPANY}",
    "document_subtype": "Invoice | Receipt",
    "document_subtype_rules": "Use 'Receipt' strictly for retail bills, POS slips, supermarket receipts (Grandiose, etc.), and fuel bills (ENOC, etc.). Use 'Invoice' ONLY for formal consultancy bills, wholesale invoices, or professional services.",
    "transaction_classification": "Expense | Income | Unknown",
    "invoice_number": "string | unknown",
    "invoice_date": "string | unknown",
    "financial_details": {{
      "currency": "string | unknown",
      "net_total": "number | unknown",
      "vat_amount": "number | unknown",
      "gross_total": "number | unknown"
    }},
    "parties_involved": {{
      "service_provider_seller": {{
        "name": "string | unknown",
        "representative": "string | unknown",
        "location": "string | unknown",
        "bank_details": "string | unknown"
      }},
      "client_buyer": {{
        "name": "string | unknown",
        "representative": "string | unknown",
        "location": "string | unknown"
      }}
    }},
    "line_items": [
      {{
        "description": "string",
        "vat_percent": "number | unknown",
        "vat_amount": "number | unknown",
        "total_price": "number | unknown"
      }}
    ],
    "service_description": "string | unknown",
    "payment_terms": "string | unknown"
  }}
}}

DOCUMENT TEXT (INVOICE OR RECEIPT)
-----------------------
{pulse_text}
-----------------------"""

        response = model.generate_content(prompt)
        result_text = response.text.strip()

        # Strip markdown code fences if present
        if "```json" in result_text:
            result_text = result_text.split("```json")[1].split("```")[0].strip()
        elif "```" in result_text:
            result_text = result_text.split("```")[1].split("```")[0].strip()

        audit = json.loads(result_text)
        analysis = audit.get("audit_analysis", {})

        # Determine document subtype
        doc_subtype = analysis.get("document_subtype", "Invoice")

        # Determine invoice_type from classification
        classification = analysis.get("transaction_classification", "Expense")
        if "income" in classification.lower():
            invoice_type = "Income"
        else:
            # Default to Expense for everything else (including Unknown)
            invoice_type = "Expense"

        # Derive party_name based on invoice_type
        parties = analysis.get("parties_involved", {})
        
        if invoice_type == "Income":
            # Income -> Focus on Client
            client = parties.get("client_buyer", {})
            name = client.get("name", "unknown") or "unknown"
            representative = client.get("representative", "unknown") or "unknown"
        else:
            # Expense (or Unknown) -> Focus on Service Provider
            seller = parties.get("service_provider_seller", {})
            name = seller.get("name", "unknown") or "unknown"
            representative = seller.get("representative", "unknown") or "unknown"

        # For Receipts, strictly use Company Name. NEVER use representative (it is often a cashier/billing person).
        # For Invoices, prioritize Representative (formal billing contact).
        # SAFETY: If the representative name contains numbers (e.g., '103939-Jireh'), it is likely a cashier ID, not a professional contact.
        is_pos_id = any(char.isdigit() for char in representative)
        
        party_name = name
        representative_name = representative if representative.lower() != "unknown" else None

        # For receipts, strictly ignore representative
        if "receipt" in doc_subtype.lower() or is_pos_id:
            representative_name = None
        
        # If representative name is same as company name, don't return redundant rep
        if representative_name == party_name:
            representative_name = None

        print(f"[AUDIT] '{filename}' ({doc_subtype}) → {invoice_type} | party_name: {party_name} | rep: {representative_name}")
        return invoice_type, party_name, representative_name

    except Exception as e:
        print(f"[AUDIT ERROR] {e}")
        return "Expense", "unknown", None

    except Exception as e:
        print(f"[AUDIT ERROR] {e}")
        return "Expense", "unknown"


def extract_document_details(file_bytes, mime_type, filename="document"):
    """
    Full pipeline:
    1. Pulse OCR → raw text
    2. Gemini classification → category (Bank Statement, Invoice, or Others)
    3. Gemini structured extraction (only for Bank Statement / Invoice) → JSON
    Returns (category, extraction_data, pulse_confidence).
    """
    if not init_vertex_ai():
        return "Others", {"error": "Vertex AI not configured"}, 0

    # Step 1: Pulse OCR
    pulse_text, pulse_confidence = extract_text_with_pulse(file_bytes, filename, mime_type)
    if not pulse_text:
        print(f"[ERROR] Pulse OCR failed for '{filename}'. Cannot proceed.")
        return "Others", {"error": "Pulse OCR failed to extract text"}, 0

    # Step 2: AI Classification
    category = classify_document_with_ai(pulse_text, filename)

    # Step 3: Discard Others — no structured data needed
    if category == "Others":
        print(f"[DISCARD] '{filename}' classified as 'Others'. Discarding — not a Bank Statement or Invoice.")
        return "Others", {"message": "Document discarded. Not a Bank Statement or Invoice."}, pulse_confidence

    # Step 3b: For invoices, run audit to get Expense/Income + party_name
    invoice_type = None
    audit_party_name = None
    audit_rep_name = None
    if category == "Invoice":
        invoice_type, audit_party_name, audit_rep_name = audit_invoice(pulse_text, filename)

    # Step 4: Structured Extraction with schema (Bank Statement or Invoice)
    schema = SCHEMAS.get(category, SCHEMAS["Invoice"])
    try:
        model = GenerativeModel(GEMINI_MODEL)
        prompt = f"""You are an expert bookkeeping data extractor.
Refine and structure the following OCR TEXT from a '{category}' document into valid JSON.

SCHEMA to follow:
{json.dumps(schema, indent=2)}

RULES:
1. Format ALL dates as YYYY-MM-DD.
2. ALL monetary amounts MUST include currency (e.g., '1500.00 AED', '200.00 EUR').
3. Extract EVERY transaction or line item as a separate object in the "Transactions" array.
4. Translate any non-English text to English.
5. Return ONLY the raw JSON — no markdown, no explanation.
6. **ACCOUNTING DIRECTION RULE (STRICT)**:
   - If this document is an **Income** invoice (issued by {AUDIT_COMPANY} to a client), MUST put the total amounts in the **debit_amount** field.
   - If this document is an **Expense** invoice or a **Receipt** (issued TO {AUDIT_COMPANY} or representing a purchase/cost), MUST put the total amounts in the **credit_amount** field.
   - For retail receipts or vendor bills (e.g., GRANDIOSE, ENOC), strictly use the **credit_amount** field.
7. **POSITIVE AMOUNTS ONLY**: All extracted monetary values (unit_price, line_total, debit_amount, credit_amount) MUST be positive numbers. 
   - For discounts, rebates, or negative line items, keep the value positive but indicate it in the `line_description` (e.g., "Discount: -10%").

FILENAME: {filename}
INVOICE TYPE: {invoice_type if category == "Invoice" else "N/A"}
OCR TEXT:
{pulse_text}
"""
        response = model.generate_content(prompt)
        result_text = response.text.strip()

        # Strip markdown code fences
        if "```json" in result_text:
            result_text = result_text.split("```json")[1].split("```")[0].strip()
        elif "```" in result_text:
            result_text = result_text.split("```")[1].split("```")[0].strip()

        extracted_json = json.loads(result_text)

        # Inject invoice_type and override party_name in every transaction
        if category == "Invoice":
            if invoice_type:
                extracted_json["invoice_type"] = invoice_type
            if audit_party_name and isinstance(extracted_json.get("Transactions"), list):
                for txn in extracted_json["Transactions"]:
                    txn["party_name"] = audit_party_name
                    if audit_rep_name:
                        txn["representative_name"] = audit_rep_name
        
        elif category == "Bank Statement":
            # For bank statements, use the bank name as the party name for all transactions
            txns = extracted_json.get("Transactions", [])
            if isinstance(txns, list) and len(txns) > 0:
                # Find the first non-empty bank name
                bank_name = "Unknown Bank"
                for txn in txns:
                    if txn.get("bank_name") and txn["bank_name"].lower() != "unknown":
                        bank_name = txn["bank_name"]
                        break
                
                # Override party_name for all transactions
                for txn in txns:
                    txn["party_name"] = bank_name

        print(f"[EXTRACT] Successfully extracted '{filename}' as '{category}'.")
        return category, extracted_json, pulse_confidence

    except Exception as e:
        print(f"[EXTRACT ERROR] {e}")
        return category, {"error": str(e)}, pulse_confidence


if __name__ == "__main__":
    print(f"Extraction module ready. Model: {GEMINI_MODEL}")
