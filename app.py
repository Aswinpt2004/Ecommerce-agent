from flask import Flask, render_template, request
from extract import extract_products
import os

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Create uploads folder if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.route("/")
def home():
    return render_template("index.html")


import json
import time
import uuid
from flask import jsonify, send_from_directory

HISTORY_FILE = "catalog_history.json"

def load_history():
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def save_history(history_data):
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history_data, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"Error saving history: {e}")


@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


@app.route("/history", methods=["GET"])
def get_history():
    return jsonify(load_history())


@app.route("/history/<item_id>", methods=["DELETE"])
def delete_history_item(item_id):
    history = load_history()
    updated_history = [item for item in history if item["id"] != item_id]
    save_history(updated_history)
    return jsonify({"status": "success", "message": "History item deleted"})


@app.route("/history/update", methods=["POST"])
def update_history():
    try:
        req_data = request.json
        item_id = req_data.get("id")
        updated_catalog = req_data.get("data")

        history = load_history()
        for item in history:
            if item["id"] == item_id:
                item["data"] = updated_catalog
                break
        save_history(history)
        return jsonify({"status": "success", "message": "History updated successfully"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500



import hashlib

def calculate_file_hash(filepath):
    hasher = hashlib.md5()
    try:
        with open(filepath, 'rb') as f:
            buf = f.read()
            hasher.update(buf)
        return hasher.hexdigest()
    except Exception:
        return None


@app.route("/upload", methods=["POST"])
def upload():
    # Check if an image was uploaded
    if "image" not in request.files:
        return jsonify({"status": "error", "message": "No image part in the request"}), 400

    image = request.files["image"]

    # Check if a file was selected
    if image.filename == "":
        return jsonify({"status": "error", "message": "No image selected for uploading"}), 400

    # Save the uploaded image
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], image.filename)
    image.save(filepath)

    try:
        # Calculate file hash to prevent duplicate API requests
        file_hash = calculate_file_hash(filepath)
        history = load_history()

        # Check for cached extraction
        cached_item = None
        if file_hash:
            for item in history:
                if item.get("file_hash") == file_hash:
                    cached_item = item
                    break

        if cached_item:
            # Refresh timestamp and move to top of history
            history.remove(cached_item)
            cached_item["timestamp"] = time.strftime("%Y-%m-%d %H:%M:%S")
            history.insert(0, cached_item)
            save_history(history)

            return jsonify({
                "status": "success",
                "id": cached_item["id"],
                "image_url": cached_item["image_url"],
                "data": cached_item["data"]
            })

        # Send image to Gemini (Cache Miss)
        result_json_str = extract_products(filepath)
        result_data = json.loads(result_json_str)

        # Save to history
        history_item = {
            "id": str(uuid.uuid4()),
            "filename": image.filename,
            "image_url": f"/uploads/{image.filename}",
            "file_hash": file_hash,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "data": result_data
        }
        history.insert(0, history_item)  # Prepend newest
        save_history(history)

        return jsonify({
            "status": "success",
            "id": history_item["id"],
            "image_url": f"/uploads/{image.filename}",
            "data": result_data
        })

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500





if __name__ == "__main__":
    app.run(debug=True)