from flask import Flask, jsonify
from config import Config
from utils.database import db
from extensions import jwt, migrate
from routes.auth import auth_bp, REVOKED_TOKENS
from routes.users import user_bp
from routes.products import prod_bp
from routes.stock import stock_bp
from flask_cors import CORS
import models  # ensures models are registered


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    CORS(app, supports_credentials=True)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)

    app.register_blueprint(auth_bp, url_prefix="/api")
    app.register_blueprint(user_bp, url_prefix="/api")
    app.register_blueprint(prod_bp, url_prefix="/api")
    app.register_blueprint(stock_bp, url_prefix="/api")

    @app.route("/")
    def home():
        return {"msg": "Inventory API running"}

    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload):
        jti = jwt_payload.get("jti")
        return jti in REVOKED_TOKENS

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"msg": "not found"}), 404

    return app


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", debug=True)
