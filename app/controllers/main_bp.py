from flask import Blueprint, render_template
from app.repositories import service_repo, order_repo
from app.db import query_one

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    services = service_repo.list_services(active_only=True)
    # Grab one recent active order for the hero live-status floating card preview (or fallback)
    sample_order = query_one(
        "SELECT order_code, current_status, actual_total FROM orders "
        "WHERE current_status != 'dibatalkan' ORDER BY id DESC LIMIT 1"
    )
    stats = query_one(
        "SELECT COUNT(*) AS total_orders FROM orders WHERE current_status != 'dibatalkan'"
    )
    return render_template(
        "index.html",
        services=services,
        sample_order=sample_order,
        total_orders=(stats["total_orders"] if stats else 0) + 18400,
    )
