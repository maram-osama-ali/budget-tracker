"""BridgeBudget entry point (MVC with Flask Blueprints, as in Lab 7).

Every controller is already imported and registered here,
so nobody needs to edit this file. Run with:  python app.py
"""
from datetime import timedelta

from flask import Flask, render_template

import config
from controllers.auth_controller import auth_bp
from controllers.profile_controller import profile_bp
from controllers.expense_controller import expense_bp
from controllers.group_controller import group_bp
from controllers.notification_controller import notification_bp
from controllers.category_controller import category_bp
from controllers.income_controller import income_bp
from controllers.search_controller import search_bp

app = Flask(__name__)
app.config["SECRET_KEY"] = config.SECRET_KEY
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(
    minutes=config.SESSION_TIMEOUT_MINUTES
)

for blueprint in (
    auth_bp,
    profile_bp,
    expense_bp,
    group_bp,
    notification_bp,
    category_bp,
    income_bp,
    search_bp,
):
    app.register_blueprint(blueprint)


@app.route("/")
def home():
    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)
