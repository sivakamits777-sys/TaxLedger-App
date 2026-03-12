import os
import sys
import json
import re
import io
import argparse
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), 'CLASSIFIER', '.env'))
from datetime import datetime
from typing import List, Dict, Any, Optional

# Force UTF-8 output for Windows console
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    except:
        pass

# ---------------------------------------------------------------------------
# Tally Integration Setup
# ---------------------------------------------------------------------------
TALLY_LIB_DIR = os.path.join(
    os.path.dirname(__file__),
    "tally_integration-1.0.0 (1)",
    "tally_integration-1.0.0"
)

try:
    from tally_integration import TallyClient
except ImportError:
    if os.path.isdir(TALLY_LIB_DIR):
        sys.path.insert(0, TALLY_LIB_DIR)
        try:
            from tally_integration import TallyClient
        except ImportError as e:
            print(f"[ERROR] Cannot import tally_integration: {e}")
            sys.exit(1)
    else:
        print("[ERROR] tally_integration package not found.")
        sys.exit(1)

# ---------------------------------------------------------------------------
# Configuration & Constants
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(__file__)
BANK_STATEMENTS_JSON = os.path.join(BASE_DIR, "local_storage", "extracted_data", "bank_statements.json")
INVOICES_JSON = os.path.join(BASE_DIR, "local_storage", "extracted_data", "invoices.json")

TALLY_URL = os.getenv("TALLY_URL", "https://p8vhhgd7-9000.inc1.devtunnels.ms")
TALLY_PORT = int(os.getenv("TALLY_PORT", "443"))

# Tally Education Mode constraints (FY 2025-26)
EDU_DATE_START = "20250401"
EDU_DATE_END   = "20260331"
EDU_FALLBACK   = "20250401"

# ---------------------------------------------------------------------------
# Shared Helpers
# ---------------------------------------------------------------------------

def to_tally_date(date_str: str) -> str:
    """Standardized date formatter for Tally Education mode."""
    if not date_str:
        return EDU_FALLBACK
    
    # Clean non-digits
    clean_date = re.sub(r'\D', '', str(date_str))
    
    # Check if already YYYYMMDD
    if len(clean_date) == 8:
        if EDU_DATE_START <= clean_date <= EDU_DATE_END:
            return clean_date
        return EDU_FALLBACK

    # Try parsing common formats
    formats = ["%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y%m%d"]
    for fmt in formats:
        try:
            dt = datetime.strptime(date_str.strip(), fmt)
            tally_fmt = dt.strftime("%Y%m%d")
            if EDU_DATE_START <= tally_fmt <= EDU_DATE_END:
                return tally_fmt
            return EDU_FALLBACK
        except:
            continue
    
    return EDU_FALLBACK

def parse_amount(amount_val) -> float:
    """Extract numeric value from various types of amount strings/floats."""
    if amount_val is None:
        return 0.0
    if isinstance(amount_val, (int, float)):
        return float(amount_val)
    
    clean_str = re.sub(r"[^\d.\-]", "", str(amount_val).replace(",", ""))
    try:
        return float(clean_str)
    except:
        return 0.0

def ensure_ledger(client: TallyClient, name: str, parent: str) -> bool:
    """Create ledger in Tally if it doesn't already exist."""
    try:
        client.create_ledger(name=name, parent=parent)
        print(f"    [LEDGER] Created: '{name}' under '{parent}'")
        return True
    except Exception as e:
        err = str(e).lower()
        if "already exists" in err or "duplicate" in err or "lineerror" in err:
            return True
        print(f"    [LEDGER WARNING] Could not create '{name}': {e}")
        return False

# ---------------------------------------------------------------------------
# XML Builders
# ---------------------------------------------------------------------------

def build_voucher_xml(vch_type: str, date: str, entries: List[Dict[str, Any]], narration: str = "", reference: str = "") -> str:
    """Generic Tally XML builder for Vouchers."""
    entries_xml = ""
    for entry in entries:
        entries_xml += f"""
                        <ALLLEDGERENTRIES.LIST>
                            <LEDGERNAME>{entry['ledger']}</LEDGERNAME>
                            <ISDEEMEDPOSITIVE>{'Yes' if entry['is_debit'] else 'No'}</ISDEEMEDPOSITIVE>
                            <AMOUNT>{entry['amount']:.2f}</AMOUNT>
                            {f"<NARRATION>{entry['narration']}</NARRATION>" if 'narration' in entry else ""}
                        </ALLLEDGERENTRIES.LIST>"""

    ref_xml = ""
    if reference:
        ref_xml = f"""
                        <VCHREFERENCE>{reference}</VCHREFERENCE>
                        <REFERENCE>{reference}</REFERENCE>
                        <REFERENCEDATE>{date}</REFERENCEDATE>"""

    xml = f"""<ENVELOPE>
    <HEADER><TALLYREQUEST>Import Data</TALLYREQUEST></HEADER>
    <BODY>
        <IMPORTDATA>
            <REQUESTDESC>
                <REPORTNAME>Vouchers</REPORTNAME>
                <STATICVARIABLES><SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT></STATICVARIABLES>
            </REQUESTDESC>
            <REQUESTDATA>
                <TALLYMESSAGE xmlns:UDF="TallyUDF">
                    <VOUCHER Action="Create" VCHTYPE="{vch_type}">
                        <DATE>{date}</DATE>
                        <VOUCHERTYPENAME>{vch_type}</VOUCHERTYPENAME>
                        {ref_xml}
                        <NARRATION>{narration}</NARRATION>
                        {entries_xml}
                    </VOUCHER>
                </TALLYMESSAGE>
            </REQUESTDATA>
        </IMPORTDATA>
    </BODY>
</ENVELOPE>"""
    return xml

# ---------------------------------------------------------------------------
# Workflows
# ---------------------------------------------------------------------------

def push_bank_statements(client: TallyClient):
    print("\n" + "="*60)
    print("  BANK STATEMENT → TALLY PUSH")
    print("="*60)
    
    if not os.path.exists(BANK_STATEMENTS_JSON):
        print(f"[SKIP] File not found: {BANK_STATEMENTS_JSON}")
        return

    with open(BANK_STATEMENTS_JSON, "r", encoding='utf-8') as f:
        data = json.load(f)

    ensure_ledger(client, "Suspense", "Suspense Accounts")
    success, fail = 0, 0

    for doc in data:
        filename = doc.get("metadata", {}).get("filename", "Unknown")
        txns = doc.get("extraction", {}).get("Transactions", [])
        
        for txn in txns:
            desc = str(txn.get("description", "")).upper()
            if any(x in desc for x in ["BROUGHT FORWARD", "CARRIED FORWARD", "TOTAL", "BALANCE"]):
                continue

            debit = parse_amount(txn.get("debit_amount"))
            credit = parse_amount(txn.get("credit_amount"))
            if debit == 0 and credit == 0: continue
            
            vch_type = "Receipt" if credit > 0 else "Payment"
            amount = credit if credit > 0 else debit
            
            bank_name = txn.get("bank_name", "Unknown Bank")
            acc_num = txn.get("account_number", "")
            bank_ledger = f"{bank_name} - {acc_num}" if acc_num else bank_name
            ensure_ledger(client, bank_ledger, "Bank Accounts")
            
            entries = []
            if vch_type == "Receipt":
                entries.append({"ledger": bank_ledger, "is_debit": True, "amount": amount, "narration": desc})
                entries.append({"ledger": "Suspense", "is_debit": False, "amount": -amount})
            else:
                entries.append({"ledger": bank_ledger, "is_debit": False, "amount": -amount, "narration": desc})
                entries.append({"ledger": "Suspense", "is_debit": True, "amount": amount})

            try:
                xml = build_voucher_xml(vch_type, to_tally_date(txn.get("transaction_date")), entries, f"Bank txn: {desc}")
                client._send_request(xml)
                print(f"    [OK] {vch_type}: {amount} - {desc[:30]}")
                success += 1
            except Exception as e:
                print(f"    [FAIL] {desc[:30]}: {e}")
                fail += 1

    print(f"\nBank Push: {success} success, {fail} failed")

def push_invoices(client: TallyClient):
    print("\n" + "="*60)
    print("  INVOICE → TALLY PUSH")
    print("="*60)

    if not os.path.exists(INVOICES_JSON):
        print(f"[SKIP] File not found: {INVOICES_JSON}")
        return

    with open(INVOICES_JSON, "r", encoding="utf-8") as f:
        records = json.load(f)

    ensure_ledger(client, "Purchase Accounts", "Purchase Accounts")
    success, fail = 0, 0

    for idx, record in enumerate(records, 1):
        filename = record.get("metadata", {}).get("filename", f"Invoice_{idx}")
        txns = record.get("extraction", {}).get("Transactions", [])
        
        # Group by invoice attributes
        groups = {}
        for txn in txns:
            inv_num = str(txn.get("reference_number") or "INV-UNKNOWN").strip()
            party = str(txn.get("party_name") or "Unknown Vendor").strip()
            date = to_tally_date(txn.get("invoice_date"))
            key = (inv_num, party, date)
            
            if key not in groups: groups[key] = []
            
            amt = parse_amount(txn.get("line_total") or txn.get("total_amount"))
            if amt == 0:
                amt = parse_amount(txn.get("unit_price")) * float(txn.get("quantity") or 1)
            
            groups[key].append({"desc": str(txn.get("line_description") or "Goods/Services"), "amt": amt})

        for (inv_num, party, date), items in groups.items():
            total = sum(i['amt'] for i in items)
            if total == 0: continue
            
            # Since extract.py now puts Income in Debit and Expense in Credit, 
            # we need to check how they are stored in the JSON.
            # Invoices are often extracted as line items.
            
            # We'll use the record's extraction invoice_type if available, 
            # or fallback to checking the columns in the items.
            is_income = extraction.get("invoice_type") == "Income"
            
            entries = []
            if is_income:
                vch_type = "Sales"
                ensure_ledger(client, party, "Sundry Debtors")
                ensure_ledger(client, "Sales Accounts", "Sales Accounts")
                for item in items:
                    entries.append({"ledger": "Sales Accounts", "is_debit": False, "amount": item['amt'], "narration": item['desc']})
                entries.append({"ledger": party, "is_debit": True, "amount": -total})
            else:
                vch_type = "Purchase"
                ensure_ledger(client, party, "Sundry Creditors")
                ensure_ledger(client, "Purchase Accounts", "Purchase Accounts")
                for item in items:
                    entries.append({"ledger": "Purchase Accounts", "is_debit": True, "amount": -item['amt'], "narration": item['desc']})
                entries.append({"ledger": party, "is_debit": False, "amount": total})
            
            try:
                xml = build_voucher_xml(vch_type, date, entries, f"Invoice: {inv_num}", inv_num)
                resp = client._send_request(xml)
                print(f"    [OK] {vch_type} #{inv_num} ({total}) - {party}")
                success += 1
            except Exception as e:
                print(f"    [FAIL] {vch_type} #{inv_num}: {e}")
                fail += 1

    print(f"\nInvoice Push: {success} success, {fail} failed")

def push_data_from_json(client: TallyClient, data: List[Dict[str, Any]]):
    """
    Processes a list of transaction records (Bank Statement or Invoice)
    and pushes them to Tally.
    """
    print("\n" + "="*60)
    print("  GENERIC JSON → TALLY PUSH")
    print("="*60)
    
    success, fail = 0, 0
    logs = []
    
    for item in data:
        try:
            item_type = item.get("type", "Unknown")
            date = to_tally_date(item.get("date"))
            desc = item.get("description", "No description")
            ledger_name = item.get("ledger", "Suspense")
            
            # Extract amount (debit or credit)
            debit_val = item.get("debit", "0")
            credit_val = item.get("credit", "0")
            
            # Clean totals and amounts
            debit = parse_amount(debit_val)
            credit = parse_amount(credit_val)
            
            if item_type == "Bank Statement":
                # Tally Debit/Credit for Receipt/Payment:
                # Receipt: Bank is Debited (-ve), Ledger is Credited (+ve)
                # Payment: Bank is Credited (+ve), Ledger is Debited (-ve)
                vch_type = "Receipt" if credit > 0 else "Payment"
                amount = credit if credit > 0 else debit
                
                ensure_ledger(client, ledger_name, "Suspense Accounts" if ledger_name == "Suspense" else "Indirect Expenses")
                
                # Dynamic Bank/Party selection for the offset side
                bank_ledger = item.get("party name") or item.get("party_name") or "Main Bank"
                ensure_ledger(client, bank_ledger, "Bank Accounts")
                
                entries = []
                if vch_type == "Receipt":
                    # Bank (Debit)
                    entries.append({"ledger": bank_ledger, "is_debit": True, "amount": -amount, "narration": desc})
                    # Income Ledger (Credit)
                    entries.append({"ledger": ledger_name, "is_debit": False, "amount": amount})
                else:
                    # Bank (Credit)
                    entries.append({"ledger": bank_ledger, "is_debit": False, "amount": amount, "narration": desc})
                    # Expense Ledger (Debit)
                    entries.append({"ledger": ledger_name, "is_debit": True, "amount": -amount})
                
                xml = build_voucher_xml(vch_type, date, entries, f"Bank Statement: {desc}")
                
            elif item_type == "Invoice":
                # Determine classification based on populated column (Debit=Income, Credit=Expense)
                is_income = credit == 0 and debit > 0
                amount = debit if is_income else credit
                
                if amount == 0: continue
                
                # Dynamic Party selection
                party_ledger = item.get("party name") or item.get("party_name") or "Generic Party"
                
                if is_income:
                    vch_type = "Sales"
                    ensure_ledger(client, party_ledger, "Sundry Debtors")
                    # Sales head
                    sales_ledger = item.get("ledger") or "Sales Accounts"
                    ensure_ledger(client, sales_ledger, "Sales Accounts")
                    # Sales (Credit, +ve), Party (Debit, -ve)
                    entries = [
                        {"ledger": sales_ledger, "is_debit": False, "amount": amount, "narration": desc},
                        {"ledger": party_ledger, "is_debit": True, "amount": -amount}
                    ]
                else:
                    vch_type = "Purchase"
                    ensure_ledger(client, party_ledger, "Sundry Creditors")
                    # Purchase head
                    purchase_ledger = item.get("ledger") or "Purchase Accounts"
                    ensure_ledger(client, purchase_ledger, "Purchase Accounts")
                    # Purchase (Debit, -ve), Party (Credit, +ve)
                    entries = [
                        {"ledger": purchase_ledger, "is_debit": True, "amount": -amount, "narration": desc},
                        {"ledger": party_ledger, "is_debit": False, "amount": amount}
                    ]
                
                xml = build_voucher_xml(vch_type, date, entries, f"Invoice: {desc}")
            else:
                msg = f"[SKIP] Unknown type for: {desc[:30]}..."
                print(f"    {msg}")
                logs.append(msg)
                continue

            client._send_request(xml)
            msg = f"[OK] {item_type} ({vch_type}): {amount} -> {ledger_name}"
            print(f"    {msg}")
            logs.append(msg)
            success += 1
            
        except Exception as e:
            msg = f"[FAIL] {item.get('description', 'Unknown')[:30]} - Error: {e}"
            print(f"    {msg}")
            logs.append(msg)
            fail += 1

    print(f"\nPush Completion: {success} success, {fail} failed")
    return success, fail, logs

# ---------------------------------------------------------------------------
# Main Entry
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Push extracted data to Tally.")
    parser.add_argument("--bank", action="store_true", help="Push bank statements")
    parser.add_argument("--invoices", action="store_true", help="Push invoices")
    parser.add_argument("--json", type=str, help="Path to a generic JSON file to push")
    parser.add_argument("--all", action="store_true", help="Push everything")
    args = parser.parse_args()

    client = TallyClient(tally_url=TALLY_URL, tally_port=TALLY_PORT)

    if args.json:
        if os.path.exists(args.json):
            with open(args.json, "r", encoding="utf-8") as f:
                data = json.load(f)
                push_data_from_json(client, data)
        else:
            print(f"[ERROR] File not found: {args.json}")
        return

    # Default to menu if no args
    if not (args.bank or args.invoices or args.all):
        print("\n--- TALLY PUSH CONSOLE ---")
        print("1. Push Bank Statements (Default path)")
        print("2. Push Invoices (Default path)")
        print("3. Push All")
        print("4. Exit")
        choice = input("\nSelect option (1-4): ")
        if choice == '1': args.bank = True
        elif choice == '2': args.invoices = True
        elif choice == '3': args.all = True
        else: sys.exit(0)

    # Test connection
    try:
        if hasattr(client, 'test_connection') and not client.test_connection():
            print(f"[ERROR] Cannot connect to Tally at {TALLY_URL}:{TALLY_PORT}. Ensure it is running.")
    except:
        pass

    if args.bank or args.all:
        push_bank_statements(client)
    
    if args.invoices or args.all:
        push_invoices(client)

if __name__ == "__main__":
    main()
