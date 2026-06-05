from flask import Flask, jsonify, request


app = Flask(__name__)
BLOCKED_PHRASES = ("spam", "scam", "forbidden")


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/moderate")
def moderate():
    payload = request.get_json(silent=True) or {}
    content = payload.get("content")
    if not isinstance(content, str):
        return jsonify({"error": "content is required and must be a string"}), 400

    normalized_content = content.lower()
    for phrase in BLOCKED_PHRASES:
        if phrase in normalized_content:
            return jsonify({"allowed": False, "reason": f"blocked_phrase:{phrase}"})

    return jsonify({"allowed": True, "reason": None})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
