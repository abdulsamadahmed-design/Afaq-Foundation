import os

from flask import Flask, g, jsonify, request
from flask_cors import CORS

import auth
import repository
from database import create_tables
from tokens import create_token, login_required


app = Flask(__name__)

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

CORS(app, resources={r"/api/*": {"origins": allowed_origins}})


def public_user(user):
    """Remove private information before sending user data."""
    if user is None:
        return None
    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"]
    }


@app.get("/api")
def api_home():
    return jsonify({"message": "Afaq Foundation API is running."})


@app.post("/api/auth/register")
def register():
    data = request.get_json(silent=True) or {}
    try:
        user = auth.register_user(
            name=data.get("name", ""),
            email=data.get("email", ""),
            password=data.get("password", ""),
            role="member"
        )
        return jsonify({
            "message": "Registration successful.",
            "user": public_user(user),
            "token": create_token(user)
        }), 201
    except ValueError as error:
        return jsonify({"error": str(error)}), 400


@app.post("/api/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    try:
        user = auth.login_user(
            email=data.get("email", ""),
            password=data.get("password", "")
        )
        return jsonify({
            "message": "Login successful.",
            "user": public_user(user),
            "token": create_token(user)
        })
    except ValueError as error:
        return jsonify({"error": str(error)}), 401


@app.get("/api/projects")
def projects():
    return jsonify(repository.get_all_projects())


@app.get("/api/projects/<int:project_id>")
def project_details(project_id):
    project = repository.get_project(project_id)
    if project is None:
        return jsonify({"error": "Project not found."}), 404
    return jsonify(project)


@app.post("/api/projects")
@login_required("project_manager", "admin", "super_admin")
def add_project():
    data = request.get_json(silent=True) or {}
    try:
        project_id = repository.create_project(
            title=data.get("title", ""),
            description=data.get("description", ""),
            category=data.get("category", ""),
            location=data.get("location", ""),
            target_amount=data.get("target_amount", 0),
            manager_id=data.get("manager_id"),
            summary=data.get("summary", ""),
            amount_raised=data.get("amount_raised", 0),
            beneficiaries=data.get("beneficiaries", 0),
            icon=data.get("icon", "🤝"),
            goals=data.get("goals", []),
            updates=data.get("updates", []),
            status=data.get("status", "active")
        )
        return jsonify(repository.get_project(project_id)), 201
    except (ValueError, TypeError) as error:
        return jsonify({"error": str(error)}), 400


@app.patch("/api/projects/<int:project_id>/status")
@login_required("project_manager", "admin", "super_admin")
def change_project_status(project_id):
    data = request.get_json(silent=True) or {}
    try:
        updated = repository.update_project_status(
            project_id,
            data.get("status", "")
        )
        if not updated:
            return jsonify({"error": "Project not found."}), 404
        return jsonify(repository.get_project(project_id))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400


@app.post("/api/donations")
@login_required()
def add_donation():
    if os.getenv("DEMO_MODE") == "true":
        return jsonify({"error": "Donations are disabled in this demo."}), 403

    data = request.get_json(silent=True) or {}
    try:
        donation_id = repository.create_donation(
            donor_id=g.current_user_id,
            project_id=data.get("project_id"),
            amount=data.get("amount", 0),
            payment_method=data.get("payment_method", "M-Pesa"),
            anonymous=data.get("anonymous", False)
        )
        return jsonify(repository.get_donation(donation_id)), 201
    except (ValueError, TypeError) as error:
        return jsonify({"error": str(error)}), 400


@app.get("/api/projects/<int:project_id>/donations")
@login_required("project_manager", "admin", "super_admin")
def project_donations(project_id):
    project = repository.get_project(project_id)
    if project is None:
        return jsonify({"error": "Project not found."}), 404
    return jsonify(repository.get_project_donations(project_id))


@app.get("/api/events")
def events():
    return jsonify(repository.get_all_events())


@app.post("/api/events")
@login_required("project_manager", "admin", "super_admin")
def add_event():
    data = request.get_json(silent=True) or {}
    try:
        event_id = repository.create_event(
            title=data.get("title", ""),
            description=data.get("description", ""),
            location=data.get("location", ""),
            event_date=data.get("event_date", ""),
            capacity=data.get("capacity", 0)
        )
        return jsonify(repository.get_event(event_id)), 201
    except (ValueError, TypeError) as error:
        return jsonify({"error": str(error)}), 400


@app.post("/api/events/<int:event_id>/volunteers")
@login_required()
def add_volunteer(event_id):
    data = request.get_json(silent=True) or {}
    try:
        volunteer_id = repository.register_volunteer(
            member_id=g.current_user_id,
            event_id=event_id
        )
        return jsonify(repository.get_volunteer(volunteer_id)), 201
    except (ValueError, TypeError) as error:
        return jsonify({"error": str(error)}), 400


@app.get("/api/events/<int:event_id>/volunteers")
@login_required("project_manager", "admin", "super_admin")
def event_volunteers(event_id):
    event = repository.get_event(event_id)
    if event is None:
        return jsonify({"error": "Event not found."}), 404
    return jsonify(repository.get_event_volunteers(event_id))


if __name__ == "__main__":
    create_tables()
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true"
    )
