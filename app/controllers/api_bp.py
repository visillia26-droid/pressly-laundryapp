from flask import Blueprint, jsonify, session
from app.repositories import notification_repo, order_repo

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/notifications/read-all", methods=["POST"])
def mark_notifications_read():
    if "user_id" not in session:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    notification_repo.mark_all_read(session["user_id"])
    return jsonify({"ok": True})


@api_bp.route("/track/<order_code>", methods=["GET"])
def track_json(order_code):
    clean_code = order_code.strip().lstrip("#").upper()
    order = order_repo.get_order_by_code(clean_code)
    if not order:
        return jsonify({"found": False}), 404
    logs = order_repo.get_order_logs(order["id"])
    return jsonify({
        "found": True,
        "order_code": order["order_code"],
        "current_status": order["current_status"],
        "payment_status": order["payment_status"],
        "actual_total": float(order["actual_total"]),
        "logs_count": len(logs),
    })
