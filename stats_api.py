from flask import Flask, jsonify, request


app = Flask(__name__)


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/stats/analyze")
def analyze():
    payload = request.get_json(silent=True) or {}
    comment_id = payload.get("id")
    author = payload.get("author")
    content = payload.get("content")
    if comment_id is None or not isinstance(author, str) or not isinstance(content, str):
        return jsonify({"error": "id, author, and content are required"}), 400

    return jsonify({
        "comment_id": comment_id,
        "author": author,
        "length": len(content),
        "word_count": len(content.split()),
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002)
