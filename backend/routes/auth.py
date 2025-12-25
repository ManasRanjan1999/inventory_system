from flask import Blueprint, request, jsonify
from utils.database import db
from models import User
from passlib.hash import bcrypt
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity, get_jwt

auth_bp = Blueprint("auth", __name__)
# Simple in-memory revoke store (replace with Redis in prod)
REVOKED_TOKENS = set()

@auth_bp.route("/auth/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")
    role = data.get("role", "staff")
    if not username or not email or not password:
        return jsonify({"msg":"username, email and password required"}), 400
    if User.query.filter((User.username==username) | (User.email==email)).first():
        return jsonify({"msg":"username or email already exists"}), 400
    user = User(username=username, email=email, password_hash=hash(password), role=role)
    db.session.add(user)
    db.session.commit()
    return jsonify({"msg":"user created","user": user.to_dict()}), 201

@auth_bp.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    username = data.get("username")
    password = data.get("password")
    if not username or not password:
        return jsonify({"msg":"username and password required"}), 400
    user = User.query.filter((User.username==username) | (User.email==username)).first()
    if not user or not (password, user.password_hash):
        return jsonify({"msg":"invalid credentials"}), 401
    access = create_access_token(identity=str(user.id))
    refresh = create_refresh_token(identity=str(user.id))
    return jsonify({"access_token": access, "refresh_token": refresh, "user": user.to_dict()}), 200

@auth_bp.route("/auth/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    identity = get_jwt_identity()
    jti = get_jwt()["jti"]
    if jti in REVOKED_TOKENS:
        return jsonify({"msg":"token revoked"}), 401
    access = create_access_token(identity=identity)
    return jsonify({"access_token": access}), 200

@auth_bp.route("/auth/logout", methods=["POST"])
@jwt_required(refresh=True)
def logout():
    jti = get_jwt()["jti"]
    REVOKED_TOKENS.add(jti)
    return jsonify({"msg":"refresh token revoked"}), 200

