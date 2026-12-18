"""BridgeBudget application factory (MVC with Flask Blueprints)."""

import os
from datetime import timedelta

from flask import (
    Flask,
    render_template,
    redirect,
    url_for,
    session,
    request
)

import config

from controllers.auth_controller import auth_bp
from controllers.profile_controller import profile_bp
from controllers.expense_controller import expense_bp
from controllers.dashboard_controller import dashboard_bp
from controllers.group_controller import group_bp
from controllers.notification_controller import notification_bp
from controllers.category_controller import category_bp
from controllers.income_controller import income_bp
from controllers.search_controller import search_bp
from controllers.settlement_controller import settlement_bp
from controllers.budget_controller import budget_bp
from controllers.report_controller import report_bp
from controllers.goal_controller import goal_bp
from controllers.shared_bill_controller import bill_bp
from controllers.recurring_controller import recurring_bp


def create_app(config_class=None, test_config=None):
    """Create and configure the Flask application."""

    app = Flask(__name__)

    if config_class is None:
        config_class = config.DevelopmentConfig

    if hasattr(config_class, "validate"):
        config_class.validate()

    app.config.from_object(config_class)

    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(
        minutes=config.SESSION_TIMEOUT_MINUTES
    )

    if test_config is not None:
        app.config.update(test_config)

    # Register all application blueprints.
    blueprints = (
        auth_bp,
        profile_bp,
        expense_bp,
        dashboard_bp,
        group_bp,
        notification_bp,
        category_bp,
        income_bp,
        search_bp,
        settlement_bp,
        budget_bp,
        report_bp,
        goal_bp,
        bill_bp,
        recurring_bp,
    )

    for blueprint in blueprints:
        app.register_blueprint(blueprint)

    # Global authentication protection.
    @app.before_request
    def require_login():
        endpoint = request.endpoint

        # Allow Flask static files.
        if endpoint == "static":
            return None

        # Allow login, registration and logout pages.
        if endpoint and endpoint.startswith("auth."):
            return None

        # All other pages require an authenticated session.
        if not session.get("user_id"):
            return redirect(url_for("auth.login"))

        return None

    @app.route("/")
    def home():
        return render_template("index.html")

    return app


app = create_app(config.ProductionConfig if os.environ.get("APP_ENV") == "production" else None)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
