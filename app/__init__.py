import os
import sys
from flask import Flask, session
from app.config import Config
from app.utils.helpers import (
    format_idr,
    effective_price,
    STATUS_FLOW,
    STATUS_LABELS,
    PAYMENT_STATUS_LABELS,
    PAYMENT_METHOD_LABELS,
    DELIVERY_TYPE_LABELS,
)
from app.repositories import notification_repo


def create_app():
    if getattr(sys, "frozen", False):
        bundle_dir = sys._MEIPASS
        app = Flask(
            __name__,
            template_folder=os.path.join(bundle_dir, "app", "templates"),
            static_folder=os.path.join(bundle_dir, "app", "static"),
        )
    else:
        app = Flask(__name__)
    app.config.from_object(Config)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    from app.db import close_connection
    app.teardown_appcontext(close_connection)

    # Register Blueprints
    from app.controllers.main_bp import main_bp
    from app.controllers.auth_bp import auth_bp
    from app.controllers.customer_bp import customer_bp
    from app.controllers.admin_bp import admin_bp
    from app.controllers.api_bp import api_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    # Jinja2 filters & globals
    app.jinja_env.filters["idr"] = format_idr
    app.jinja_env.globals["effective_price"] = effective_price
    app.jinja_env.globals["STATUS_FLOW"] = STATUS_FLOW
    app.jinja_env.globals["STATUS_LABELS"] = STATUS_LABELS
    app.jinja_env.globals["PAYMENT_STATUS_LABELS"] = PAYMENT_STATUS_LABELS
    app.jinja_env.globals["PAYMENT_METHOD_LABELS"] = PAYMENT_METHOD_LABELS
    app.jinja_env.globals["DELIVERY_TYPE_LABELS"] = DELIVERY_TYPE_LABELS

    @app.context_processor
    def inject_header_context():
        user_id = session.get("user_id")
        unread_count = 0
        recent_notifications = []
        if user_id:
            try:
                unread_count = notification_repo.unread_count_for_user(user_id)
                recent_notifications = notification_repo.list_notifications_for_user(user_id, limit=5)
            except Exception:
                unread_count = 0
                recent_notifications = []
        return {
            "unread_count": unread_count,
            "recent_notifications": recent_notifications,
        }

    return app
