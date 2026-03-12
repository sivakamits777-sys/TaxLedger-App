import sqlite3
import numpy as np
import faiss
import os
import pandas as pd
from sentence_transformers import SentenceTransformer

class StandaloneLedgerModel:
    """
    A standalone, scalable ledger mapping engine using Semantic Search (SentenceTransformers),
    Vector Datastore (FAISS), and persistent metadata storage (SQLite).
    """
    def __init__(self, db_path="ledger.db", index_path="ledger.index", confidence_threshold=0.5):
        self.db_path = db_path
        self.index_path = index_path
        self.confidence_threshold = confidence_threshold
        self.embedding_dim = 384  # Dimension for all-MiniLM-L6-v2
        
        # 1. Initialize SQLite Database
        self._init_db()
        
        # 2. Initialize SentenceTransformer Model (Lazy loaded to speed up starting server)
        self._model = None

        # 3. Initialize FAISS Index
        if os.path.exists(self.index_path):
            print("Loading existing FAISS index...")
            try:
                self.index = faiss.read_index(self.index_path)
                # Ensure it is wrapped in an IDMap to handle custom IDs if not already
                if not isinstance(self.index, faiss.IndexIDMap):
                    pass # read_index reads the exact saved type. 
            except Exception as e:
                print(f"Error loading index: {e}. Recreating empty.")
                self.index = faiss.IndexIDMap(faiss.IndexFlatL2(self.embedding_dim))
        else:
            print("Creating new empty FAISS index...")
            # L2 distance index wrapped in ID Map to link vectors to SQLite row IDs
            flat_index = faiss.IndexFlatL2(self.embedding_dim)
            self.index = faiss.IndexIDMap(flat_index)

    @property
    def model(self):
        if getattr(self, '_model', None) is None:
            print("Loading AI Model (SentenceTransformer) lazily...")
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer('all-MiniLM-L6-v2')
            print("Model loaded.")
        return self._model

    def _init_db(self):
        """Creates the necessary SQLite tables if they don't exist."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS transactions
                     (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                      description TEXT, 
                      ledger TEXT,
                      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        c.execute('CREATE INDEX IF NOT EXISTS idx_desc ON transactions(description)')
        conn.commit()
        conn.close()

    def load_historical_data(self, file_path, desc_col, ledger_col):
        """
        Builds the knowledge base from a historical CSV or Excel file.
        Uses batch processing for high-speed embedding generation.
        """
        print(f"Loading historical data from {file_path}...")
        
        # 1. Read File
        try:
            if str(file_path).endswith('.csv'):
                df = pd.read_csv(file_path)
            elif str(file_path).endswith(('.xls', '.xlsx')):
                df = pd.read_excel(file_path)
            else:
                raise ValueError("Unsupported file format. Use .csv or .xlsx")
        except Exception as e:
            print(f"Error reading file: {e}")
            return False

        # Validate columns
        if desc_col not in df.columns or ledger_col not in df.columns:
            print(f"Error: Columns '{desc_col}' or '{ledger_col}' not found in file.")
            print(f"Available columns: {df.columns.tolist()}")
            return False

        # Clean data
        df = df.dropna(subset=[desc_col, ledger_col])
        descriptions = df[desc_col].astype(str).tolist()
        ledgers = df[ledger_col].astype(str).tolist()
        
        total_records = len(descriptions)
        if total_records == 0:
            print("No valid records found after removing empty rows.")
            return False
            
        print(f"Found {total_records} valid records. Processing vectors (this may take a moment)...")

        # 2. Batch Vectorization (Much faster than 1-by-1)
        vectors = self.model.encode(descriptions, batch_size=64, show_progress_bar=True)
        vectors_np = np.array(vectors).astype('float32')

        # 3. Add to SQLite in bulk
        print("Saving to SQLite database...")
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # We need the generated IDs to feed into FAISS
        # SQLite's executemany doesn't return the inserted IDs easily if we rely on AUTOINCREMENT, 
        # but we can fetch them or control insertion.
        # Safest way for mapping: insert one by one or fetch max id before/after
        
        start_id = 1
        c.execute("SELECT MAX(id) FROM transactions")
        max_id_row = c.fetchone()
        if max_id_row and max_id_row[0] is not None:
             start_id = max_id_row[0] + 1

        db_records = [(descriptions[i], ledgers[i]) for i in range(total_records)]
        c.executemany("INSERT INTO transactions (description, ledger) VALUES (?, ?)", db_records)
        conn.commit()
        
        # Calculate the IDs assigned to these new records
        end_id = start_id + total_records
        inserted_ids = np.arange(start_id, end_id).astype('int64')
        conn.close()

        # 4. Add to FAISS
        print("Indexing vectors in FAISS...")
        self.index.add_with_ids(vectors_np, inserted_ids)
        
        # 5. Save FAISS index
        faiss.write_index(self.index, self.index_path)
        
        print(f"Successfully loaded and indexed {total_records} historical records.")
        return True

    def add_entry(self, description, ledger):
        """
        Incremental learning: Adds a single new transaction and its ledger mapping.
        Use this when a user manually categorizes a new item.
        """
        # 1. Vectorize
        vector = self.model.encode([description])[0]
        
        # 2. Add to SQLite
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute("INSERT INTO transactions (description, ledger) VALUES (?, ?)", (description, ledger))
        new_id = c.lastrowid
        conn.commit()
        conn.close()

        # 3. Add to FAISS
        vector_np = np.array([vector]).astype('float32')
        ids_np = np.array([new_id]).astype('int64')
        self.index.add_with_ids(vector_np, ids_np)
        
        # 4. Save Index to disk
        faiss.write_index(self.index, self.index_path)
        return True

    def predict(self, description, k=1):
        """
        Predicts the ledger category for a given description based on semantic similarity.
        Returns (predicted_ledger, confidence_score, matched_historical_description).
        If confidence is below threshold, returns (None, confidence, None).
        """
        if self.index.ntotal == 0:
            return None, 0.0, None

        # 1. Vectorize input
        vector = self.model.encode([description])[0]
        vector_np = np.array([vector]).astype('float32')

        # 2. Search FAISS index
        distances, ids = self.index.search(vector_np, k)
        
        best_id = ids[0][0]
        best_dist = distances[0][0]
        
        if best_id == -1:
            return None, 0.0, None
            
        # Convert L2 Squared distance to Cosine Similarity equivalent (vectors are unit length)
        # Cosine Similarity = 1 - (L2^2 / 2). Range is [-1, 1].
        cosine_sim = 1.0 - (best_dist / 2.0)
        
        # Shift to 0-1 confidence range where 0 is opposite, 0.5 is orthogonal, 1.0 is identical
        confidence = (cosine_sim + 1.0) / 2.0

        # Apply confidence threshold
        if confidence < self.confidence_threshold:
             return None, float(confidence), None

        # 3. Fetch exact details from Database
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute("SELECT description, ledger FROM transactions WHERE id=?", (int(best_id),))
        result = c.fetchone()
        conn.close()

        if result:
            matched_desc, matched_ledger = result
            return matched_ledger, float(confidence), matched_desc
        else:
            return None, 0.0, None

    def get_all_ledgers(self):
        """Returns a list of all unique curated ledgers from the database"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        try:
            c.execute("SELECT DISTINCT ledger FROM transactions WHERE ledger IS NOT NULL AND ledger != ''")
            results = [row[0] for row in c.fetchall()]
            return sorted(results)
        except sqlite3.OperationalError:
            return [] # Table might not exist yet if init failed somehow
        finally:
            conn.close()

    def get_all_data(self):
        """Returns all historical data from the database"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        try:
            c.execute("SELECT id, description, ledger, created_at FROM transactions ORDER BY created_at DESC")
            data = [{"id": row[0], "description": row[1], "ledger": row[2], "date": row[3]} for row in c.fetchall()]
            return data
        except sqlite3.OperationalError:
            return []
        finally:
            conn.close()

    def clear_data(self):
        """Clears all historical data and resets the vector index"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        try:
            c.execute("DELETE FROM transactions")
            conn.commit()
            
            # Reset FAISS index
            self.index.reset()
            faiss.write_index(self.index, self.index_path)
            return True
        except sqlite3.OperationalError:
            return False
        finally:
            conn.close()
