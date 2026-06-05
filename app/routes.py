import os

import requests
from flask import Blueprint, jsonify, request

from app.database import db
from app.models import Comment


bp = Blueprint("api", __name__)


@bp.get("/health")
def health():
    return jsonify({"status": "ok, third test"})


@bp.get("/comments")
def list_comments():
    comments = Comment.query.order_by(Comment.created_at.asc()).all()
    return jsonify([comment.to_dict() for comment in comments])


@bp.post("/comments")
def create_comment():
    payload = request.get_json(silent=True) or {}
    author = _clean_required_string(payload.get("author"))
    content = _clean_required_string(payload.get("content"))

    errors = {}
    if author is None:
        errors["author"] = "author is required and cannot be blank"
    if content is None:
        errors["content"] = "content is required and cannot be blank"

    if errors:
        return jsonify({"errors": errors}), 400

    moderation_response, moderation_error = _moderate_content(content)
    if moderation_error is not None:
        return jsonify({"error": moderation_error}), 503
    if not moderation_response.get("allowed", False):
        return jsonify({
            "error": "comment rejected by moderation",
            "reason": moderation_response.get("reason"),
        }), 400

    comment = Comment(author=author, content=content)
    db.session.add(comment)
    db.session.commit()

    response = comment.to_dict()
    stats, stats_warning = _analyze_comment(response)
    if stats is not None:
        response["stats"] = stats
    if stats_warning is not None:
        response["warning"] = stats_warning

    return jsonify(response), 201


def _moderate_content(content: str) -> tuple[dict, str | None]:
    url = os.environ.get("MODERATION_API_URL")
    if not url:
        return {"allowed": True}, None

    try:
        response = requests.post(url, json={"content": content}, timeout=3)
        response.raise_for_status()
        result = response.json()
        if not isinstance(result, dict):
            raise ValueError("moderation-api returned invalid JSON")
        return result, None
    except (requests.RequestException, ValueError):
        return {}, "moderation-api unavailable"


def _analyze_comment(comment: dict) -> tuple[dict | None, str | None]:
    url = os.environ.get("STATS_API_URL")
    if not url:
        return None, None

    try:
        payload = {key: comment[key] for key in ("id", "author", "content")}
        response = requests.post(url, json=payload, timeout=3)
        response.raise_for_status()
        result = response.json()
        if not isinstance(result, dict):
            raise ValueError("stats-api returned invalid JSON")
        return result, None
    except (requests.RequestException, ValueError):
        return None, "stats-api unavailable"


def _clean_required_string(value) -> str | None:
    if not isinstance(value, str):
        return None

    cleaned = value.strip()
    if not cleaned:
        return None

    return cleaned
