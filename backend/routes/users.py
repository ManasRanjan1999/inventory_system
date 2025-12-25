from flask import Blueprint, request, jsonify
from utils.database import db
from models import User
from flask_jwt_extended import jwt_required, get_jwt_identity
from passlib.hash import bcrypt

user_bp = Blueprint("users", __name__)

def require_admin(func):
    def wrapper(*args, **kwargs):
        uid = get_jwt_identity()
        user = User.query.get(uid)
        if not user or user.role != "admin":
            return jsonify({"msg":"admin required"}), 403
        return func(*args, **kwargs)
    wrapper.__name__ = func.__name__
    return wrapper

@user_bp.route("/users", methods=["GET"])
@jwt_required()
def list_users():
    page = int(request.args.get("page", 1))
    per = int(request.args.get("per_page", 50))
    q = User.query.order_by(User.id.desc()).paginate(page=page, per_page=per, error_out=False)
    return jsonify({"items":[u.to_dict() for u in q.items], "total": q.total, "page": q.page, "per_page": q.per_page}), 200

@user_bp.route("/users/<int:id>", methods=["GET"])
@jwt_required()
def get_user(id):
    u = User.query.get_or_404(id)
    return jsonify(u.to_dict()), 200

@user_bp.route("/users", methods=["POST"])
@jwt_required()
@require_admin
def create_user():
    data = request.get_json() or {}
    if not data.get("username") or not data.get("email") or not data.get("password"):
        return jsonify({"msg":"username, email and password required"}), 400
    if User.query.filter((User.username==data["username"]) | (User.email==data["email"])).first():
        return jsonify({"msg":"username or email exists"}), 400
    user = User(username=data["username"], email=data["email"], password_hash= hash(data["password"]), role=data.get("role","staff"))
    db.session.add(user)
    db.session.commit()
    return jsonify(user.to_dict()), 201

@user_bp.route("/users/<int:id>", methods=["PUT"])
@jwt_required()
@require_admin
def update_user(id):
    u = User.query.get_or_404(id)
    data = request.get_json() or {}
    u.username = data.get("username", u.username)
    u.email = data.get("email", u.email)
    if data.get("password"):
        u.password_hash = hash(data["password"])
    u.role = data.get("role", u.role)
    db.session.commit()
    return jsonify(u.to_dict()), 200

@user_bp.route("/users/<int:id>", methods=["DELETE"])
@jwt_required()
@require_admin
def delete_user(id):
    u = User.query.get_or_404(id)
    db.session.delete(u)
    db.session.commit()
    return jsonify({"msg":"deleted"}), 200

