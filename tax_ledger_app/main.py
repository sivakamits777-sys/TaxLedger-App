import os
import sys
import mimetypes
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse

from pydantic import BaseModel
from typing import List, Dict, Any
import shutil

# Setup path so importing from CLASSIFIER works transparently
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'CLASSIFIER'))
# Setup path for LEDGER module
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'LEDGER'))

from extract import extract_document_details
from storage import save_to_local_storage
from config import EXTRACTIONS_DIR
from standalone_ledger_model import StandaloneLedgerModel

app = FastAPI(title="10xLedger API")

LOCAL_STORAGE_DIR = os.path.join(os.path.dirname(__file__), 'local_storage')
os.makedirs(LOCAL_STORAGE_DIR, exist_ok=True)

print("Initializing Bank Ledger AI...")
bank_ledger = StandaloneLedgerModel(
    db_path=os.path.join(LOCAL_STORAGE_DIR, 'bank_ledger.db'),
    index_path=os.path.join(LOCAL_STORAGE_DIR, 'bank_ledger.index')
)

print("Initializing Invoice Ledger AI...")
invoice_ledger = StandaloneLedgerModel(
    db_path=os.path.join(LOCAL_STORAGE_DIR, 'invoice_ledger.db'),
    index_path=os.path.join(LOCAL_STORAGE_DIR, 'invoice_ledger.index')
)

class PredictRequest(BaseModel):
    descriptions: List[str]

class LearnRequest(BaseModel):
    description: str
    ledger: str

class LearnBatchItem(BaseModel):
    description: str
    ledger: str

class LearnBatchRequest(BaseModel):
    items: List[LearnBatchItem]

# API Routes
@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No selected file")
    
    try:
        file_bytes = await file.read()
        mime_type = file.content_type or mimetypes.guess_type(file.filename)[0] or 'application/octet-stream'
        
        category, extraction_data, _ = extract_document_details(file_bytes, mime_type, file.filename)
        
        if category == "Unknown":
            return {
                "status": "discarded",
                "message": f"'{file.filename}' could not be classified into a known category. Discarding."
            }
            
        if not extraction_data or (isinstance(extraction_data, dict) and "error" in extraction_data):
            err = extraction_data.get("error", "Unknown error") if isinstance(extraction_data, dict) else "Extraction failed"
            raise HTTPException(status_code=500, detail=err)
            
        # Save to consolidated category JSON
        doc_path, json_path = save_to_local_storage(file_bytes, extraction_data, category, file.filename)
        
        return {
            "status": "success",
            "category": category,
            "extraction": extraction_data,
            "saved_to": json_path,
            "filename": file.filename
        }
        
    except Exception as e:
        print(f"[ERROR] Upload failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

import json
@app.post("/api/data/clear/{category}")
def clear_json_data(category: str):
    if category == "invoices":
        filename = "invoices.json"
    elif category == "bank-statements":
        filename = "bank_statements.json"
    else:
        raise HTTPException(status_code=400, detail="Invalid category")
        
    file_path = os.path.join(EXTRACTIONS_DIR, filename)
    if os.path.exists(file_path):
        try:
            os.remove(file_path)
            return {"status": "success", "message": f"Deleted {category} stored data."}
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    return {"status": "success", "message": "No data found to delete."}

@app.get("/api/data/{category}")
def get_data(category: str):
    """Fetches extracted data from the specified category JSON."""
    filename = ""
    if category == "invoices":
        filename = "invoices.json"
    elif category == "bank-statements":
        filename = "bank_statements.json"
    else:
        raise HTTPException(status_code=400, detail="Invalid category")
        
    file_path = os.path.join(EXTRACTIONS_DIR, filename)
    if not os.path.exists(file_path):
        return []
        
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load data: {str(e)}")

@app.get("/api/data/recent-uploads")
def get_recent_uploads():
    """Fetches metadata of all processed documents from all JSON files, sorted by newest."""
    if not os.path.exists(EXTRACTIONS_DIR):
        return []
    
    all_uploads = []
    
    for filename in os.listdir(EXTRACTIONS_DIR):
        if filename.endswith(".json"):
            file_path = os.path.join(EXTRACTIONS_DIR, filename)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for item in data:
                        metadata = item.get("metadata")
                        if metadata:
                            all_uploads.append(metadata)
            except Exception as e:
                print(f"[API ERROR] Failed reading {filename}: {e}")
                
    # Sort by processed_at descending
    all_uploads.sort(key=lambda x: x.get("processed_at", ""), reverse=True)
    
    # Return top 10 recent
    return all_uploads[:10]

# ================= LEDGER ENDPOINTS =================

def get_engine(category: str):
    if category.lower() in ['bank-statements', 'bank statements', 'bank', 'bank_statements.json']:
        return bank_ledger
    elif category.lower() in ['invoices', 'invoice', 'invoices.json']:
        return invoice_ledger
    raise HTTPException(status_code=400, detail="Invalid ledger category")

@app.get("/api/ledger/categories/{category}")
def get_ledger_categories(category: str):
    engine = get_engine(category)
    ledgers = engine.get_all_ledgers()
    return {"status": "success", "ledgers": ledgers}

@app.get("/api/ledger/historic/{category}")
def get_historic_data(category: str):
    engine = get_engine(category)
    data = engine.get_all_data()
    return {"status": "success", "data": data}

@app.post("/api/ledger/clear/{category}")
def clear_historic_data(category: str):
    engine = get_engine(category)
    success = engine.clear_data()
    if success:
        return {"status": "success", "message": f"Cleared {category} historical data"}
    else:
        raise HTTPException(status_code=500, detail="Failed to clear historical data")

@app.post("/api/ledger/train/{category}")
async def train_ledger(category: str, file: UploadFile = File(...)):
    engine = get_engine(category)
    if not file.filename:
        raise HTTPException(status_code=400, detail="No selected file")
    
    # Save file temporarily to disk to feed to pandas
    temp_path = os.path.join(LOCAL_STORAGE_DIR, f"temp_{file.filename}")
    try:
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        success = engine.load_historical_data(
            file_path=temp_path, 
            desc_col="Description", # Hardcoding column expectations matching the UI
            ledger_col="Ledger"
        )
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
            
    if success:
        return {"status": "success", "message": f"Trained {category} ledger model successfully"}
    else:
        raise HTTPException(status_code=500, detail="Failed to train model. Ensure CSV has 'Description' and 'Ledger' columns.")

@app.post("/api/ledger/predict/{category}")
def predict_ledger(category: str, req: PredictRequest):
    engine = get_engine(category)
    predictions = []
    
    for desc in req.descriptions:
        if not desc or desc.strip() == '-' or desc.strip() == '':
            predictions.append({"description": desc, "ledger": None, "confidence": 0.0, "match": None})
            continue
            
        pred_ledger, conf, match_desc = engine.predict(desc)
        predictions.append({
            "description": desc,
            "ledger": pred_ledger,
            "confidence": conf,
            "match": match_desc
        })
        
    return {"status": "success", "predictions": predictions}

@app.post("/api/ledger/learn/{category}")
def learn_ledger(category: str, req: LearnRequest):
    engine = get_engine(category)
    engine.add_entry(req.description, req.ledger)
    return {"status": "success", "message": f"Added mapping for '{req.description}' to '{req.ledger}'"}

@app.post("/api/ledger/learn_batch/{category}")
def learn_ledger_batch(category: str, req: LearnBatchRequest):
    engine = get_engine(category)
    count = 0
    # Add to SQLite DB and FAISS index
    for item in req.items:
        if item.description and item.ledger and item.ledger != "Unassigned":
            engine.add_entry(item.description, item.ledger)
            count += 1
            
    # Persist the finalized ledgers into the JSON files
    filename = "invoices.json" if category == "invoices" else "bank_statements.json"
    file_path = os.path.join(EXTRACTIONS_DIR, filename)
    
    if os.path.exists(file_path):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            # Create a lookup mapping for O(1) matching
            ledger_map = {item.description: item.ledger for item in req.items if item.ledger != "Unassigned"}
            
            for doc in data:
                extractions = doc.get("extraction", {})
                txns = extractions.get("Transactions", [])
                for txn in txns:
                    desc_to_check = ""
                    if category == "invoices":
                        desc_to_check = txn.get("line_description") or txn.get("party_name") or ""
                    else:
                        desc_to_check = txn.get("description") or txn.get("party_name") or ""
                        
                    if desc_to_check in ledger_map:
                        txn["ledger"] = ledger_map[desc_to_check]
                        
            # Write back
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            print(f"[ERROR] Failed to persist finalized ledgers to JSON: {e}")
            
    return {"status": "success", "message": f"Successfully finalized and saved {count} ledgers."}

# ================= DATA EDITING & DELETION =================

class DeleteRequestItem(BaseModel):
    doc_idx: int
    txn_idx: int

class DeleteRequest(BaseModel):
    pass  # We receive a list directly but FastAPI handles List[Model] nicely

class UpdateRequestItem(BaseModel):
    doc_idx: int
    txn_idx: int
    fields: Dict[str, Any]

@app.post("/api/data/delete/{category}")
def delete_extracted_data(category: str, deletes: List[DeleteRequestItem]):
    filename = "invoices.json" if category == "invoices" else "bank_statements.json"
    file_path = os.path.join(EXTRACTIONS_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Data file not found")
        
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        # Delete from highest index first to avoid shifting issues if same doc
        # Group by doc_idx
        from collections import defaultdict
        del_map = defaultdict(list)
        for d in deletes:
            del_map[d.doc_idx].append(d.txn_idx)
            
        for doc_idx, txn_indices in del_map.items():
            if 0 <= doc_idx < len(data):
                extractions = data[doc_idx].get("extraction", {})
                txns = extractions.get("Transactions", [])
                
                # Sort indices descending to safely pop
                for t_idx in sorted(txn_indices, reverse=True):
                    if 0 <= t_idx < len(txns):
                        txns.pop(t_idx)
                        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4)
            
        return {"status": "success"}
    except Exception as e:
        print(f"[API ERROR] Deletion failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/data/update/{category}")
def update_extracted_data(category: str, updates: List[UpdateRequestItem]):
    filename = "invoices.json" if category == "invoices" else "bank_statements.json"
    file_path = os.path.join(EXTRACTIONS_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Data file not found")
        
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        for upd in updates:
            doc_idx, txn_idx, fields = upd.doc_idx, upd.txn_idx, upd.fields
            if 0 <= doc_idx < len(data):
                extractions = data[doc_idx].get("extraction", {})
                txns = extractions.get("Transactions", [])
                if 0 <= txn_idx < len(txns):
                    txn = txns[txn_idx]
                    for k, v in fields.items():
                        # Handle special mapping for date if standard name isn't used
                        if k == 'date':
                            if category == 'invoices':
                                txn['invoice_date'] = v
                            else:
                                txn['transaction_date'] = v
                                txn['statement_date'] = v
                        else:
                            txn[k] = v
                            
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4)
            
        return {"status": "success"}
    except Exception as e:
        print(f"[API ERROR] Update failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ================= TALLY INTEGRATION =================
try:
    from push_to_tally import TallyClient, push_data_from_json, TALLY_URL, TALLY_PORT
except ImportError:
    pass # Will be handled by the route if called

class TallyPushRequest(BaseModel):
    data: List[Dict[str, Any]]

@app.get("/api/tally/status")
def tally_status():
    try:
        from push_to_tally import TallyClient, TALLY_URL, TALLY_PORT
        client = TallyClient(tally_url=TALLY_URL, tally_port=TALLY_PORT)
        if hasattr(client, 'test_connection') and client.test_connection():
            return {"status": "success", "connected": True, "url": f"{TALLY_URL}:{TALLY_PORT}"}
        return {"status": "success", "connected": False, "url": f"{TALLY_URL}:{TALLY_PORT}"}
    except Exception as e:
        return {"status": "error", "connected": False, "detail": str(e)}

@app.post("/api/tally/push")
def tally_push(req: TallyPushRequest):
    try:
        from push_to_tally import TallyClient, push_data_from_json, TALLY_URL, TALLY_PORT
        client = TallyClient(tally_url=TALLY_URL, tally_port=TALLY_PORT)
        
        # Test connection first
        if hasattr(client, 'test_connection') and not client.test_connection():
            raise HTTPException(status_code=503, detail="Tally connection failed. Ensure Tally ERP 9 / Tally Prime is running and accessible.")
            
        success, fail, logs = push_data_from_json(client, req.data)
        return {
            "status": "success",
            "pushed": success,
            "failed": fail,
            "logs": logs
        }
    except Exception as e:
        print(f"[ERROR] Tally push failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# UI Routes - Catch all for serving static files in the root folder
@app.get("/")
def read_root():
    return FileResponse(os.path.join(os.path.dirname(__file__), "index.html"))

@app.get("/{filename}")
def read_static(filename: str):
    base_dir = os.path.dirname(__file__)
    file_path = os.path.join(base_dir, filename)
    if os.path.exists(file_path) and os.path.isfile(file_path):
        return FileResponse(file_path)
    raise HTTPException(status_code=404, detail="File not found")

if __name__ == "__main__":
    import uvicorn
    print("\n==================================================")
    print("   10xLedger FastAPI Server")
    print("   Running at http://127.0.0.1:8000")
    print("==================================================\n")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
