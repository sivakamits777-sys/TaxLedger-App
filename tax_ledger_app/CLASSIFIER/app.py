import os
import mimetypes
from flask import Flask, render_template, request, jsonify
from config import print_diagnostics

app = Flask(__name__)
print_diagnostics()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({"status": "error", "message": "No file part"}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({"status": "error", "message": "No selected file"}), 400

    try:
        filename = file.filename
        file_bytes = file.read()
        mime_type = mimetypes.guess_type(filename)[0] or 'application/octet-stream'

        print(f"\n[UI] Processing uploaded file: {filename}")

        # Full pipeline: Pulse OCR → AI Classification → Schema Extraction
        from extract import extract_document_details
        from storage import save_to_local_storage

        category, extraction_data, _ = extract_document_details(file_bytes, mime_type, filename)

        if category == "Others":
            print(f"[DISCARD] '{filename}' could not be classified. Discarding.")
            return jsonify({
                "status": "discarded",
                "message": f"'{filename}' was discarded — could not be classified as a Bank Statement or Invoice."
            }), 200

        if not extraction_data or (isinstance(extraction_data, dict) and "error" in extraction_data):
            err = extraction_data.get("error", "Unknown error") if isinstance(extraction_data, dict) else "Extraction failed"
            return jsonify({"status": "error", "message": err}), 500

        # Save to consolidated category JSON
        doc_path, json_path = save_to_local_storage(file_bytes, extraction_data, category, filename)

        return jsonify({
            "status": "success",
            "category": category,
            "extraction": extraction_data,
            "saved_to": json_path
        })

    except Exception as e:
        print(f"[ERROR] Upload failed: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


if __name__ == "__main__":
    print("\n==================================================")
    print("   LOCAL BOOKKEEPING CLASSIFIER TEST UI")
    print("   Running at http://127.0.0.1:5000")
    print("==================================================\n")
    app.run(debug=True, port=5000)


