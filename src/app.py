import os
from functools import wraps

from flask import Flask, request, jsonify, Response, render_template

from users import users, mask_password
from tasks import tasks, last_run_times, start_scheduler

app = Flask(__name__)

FLAG_FILE = "flag.txt"
TIME_FILE = "current_time.txt"


# --- Helpers -----------------------------------------------------------------


def get_basic_auth():
    auth = request.authorization
    if not auth:
        return None, None
    return auth.username, auth.password


def require_admin(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        username, password = get_basic_auth()
        if not username or username not in users:
            return Response("Authentication error! User doesn't exist\n", status=401, headers={
                "WWW-Authenticate": 'Basic realm="Login Required"'
            })

        user = users[username]
        if user["password"] != password:
            return Response("Authentication error! Wrong password\n", status=403)

        if user.get("role") != "admin":
            return Response("Authentication error! Only admins allowed\n", status=403)

        return f(*args, **kwargs)

    return wrapper


# Start scheduler thread
start_scheduler()


# --- API Endpoints -----------------------------------------------------------


@app.route("/user", methods=["GET"])
def get_users():
  result = []
  for name, user in users.items():
    result.append({
      "name": user["name"],
      "role": user["role"],
      "password": mask_password(user["password"])
    })
  return jsonify({"users": result})


@app.route("/user", methods=["POST", "PUT", "DELETE", "PATCH"])
def user_method_error():
  return jsonify({"error": "User management is located at /user/<name>"}), 405


@app.route("/user/<name>", methods=["GET"])
def get_user(name):
    user = users.get(name)
    if not user:
        return jsonify({"error": "User not found"}), 404

    # Return with masked password
    return jsonify({
        "name": user["name"],
        "role": user["role"],
        "password": mask_password(user["password"])
    })


@app.route("/user/<name>", methods=["PUT", "POST"])
def put_user(name):
    try:
        data = request.get_json(force=True)
    except Exception:
        return jsonify({"error": "Invalid JSON"}), 400

    # Allow updating/creating any user, including admin, with no auth.
    # This is intentional for the challenge.
    role = data.get("role", "user")
    password = data.get("password", "")

    if not password:
        return jsonify({"error": "Password required"}), 400

    users[name] = {
        "name": name,
        "role": role,
        "password": password
    }

    return jsonify({"status": "ok"})


@app.route("/user/<name>", methods=["DELETE"])
def delete_user(name):
    if name == "admin":
        return jsonify({"error": "Cannot delete admin user"}), 403
    if name in users:
        del users[name]
        return jsonify({"status": "deleted"})
    return jsonify({"error": "User not found"}), 404


@app.route("/time", methods=["GET"])
def get_time():
    if not os.path.exists(TIME_FILE):
        # Initialize with something if missing
        with open(TIME_FILE, "w") as f:
            f.write("00:00:00")

    with open(TIME_FILE, "r") as f:
        content = f.read().strip()

    # Wrap into a JSON structure
    return jsonify({"time": content, "source": TIME_FILE})


@app.route("/task/<task_name>", methods=["GET"])
@require_admin
def get_task(task_name):
    task = tasks.get(task_name)
    if not task:
        return jsonify({"error": "Task not found"}), 404

    return jsonify({
        "name": task["name"],
        "command": task["command"],
        "interval": task["interval"]
    })


@app.route("/task/<task_name>", methods=["PUT"])
@require_admin
def put_task(task_name):
    """Create or replace a task (requires all fields)."""
    try:
        data = request.get_json(force=True)
    except Exception:
        return jsonify({"error": "Invalid JSON"}), 400

    # PUT requires all fields
    if "command" not in data:
        return jsonify({"error": "command is required"}), 400
    if "interval" not in data:
        return jsonify({"error": "interval is required"}), 400
    
    try:
        interval = float(data["interval"])
    except ValueError:
        return jsonify({"error": "interval must be a number"}), 400
    
    tasks[task_name] = {
        "name": task_name,
        "command": data["command"],
        "interval": max(0.1, interval)
    }

    return jsonify({"status": "ok"})


@app.route("/task/<task_name>", methods=["PATCH"])
@require_admin
def patch_task(task_name):
    """Partially update an existing task."""
    if task_name not in tasks:
        return jsonify({"error": "Task not found"}), 404

    try:
        data = request.get_json(force=True)
    except Exception:
        return jsonify({"error": "Invalid JSON"}), 400

    task = tasks[task_name]
    
    if "command" in data:
        task["command"] = data["command"]
    
    if "interval" in data:
        try:
            interval = float(data["interval"])
            task["interval"] = max(0.1, interval)
        except ValueError:
            return jsonify({"error": "interval must be a number"}), 400

    return jsonify({"status": "ok"})


@app.route("/task/<task_name>", methods=["DELETE"])
@require_admin
def delete_task(task_name):
    """Delete a task."""
    if task_name not in tasks:
        return jsonify({"error": "Task not found"}), 404
    
    del tasks[task_name]
    if task_name in last_run_times:
        del last_run_times[task_name]
    
    return jsonify({"status": "deleted"})


@app.route("/", methods=["GET"])
def index():
    """Serve the simple time-focused page at the root."""
    return render_template("time_page.html")


@app.route("/task", methods=["GET"])
def list_tasks():
    """List all tasks."""
    result = []
    for task_name, task in tasks.items():
        result.append({
            "name": task["name"],
            "command": task["command"],
            "interval": task["interval"]
        })
    
    return jsonify({"tasks": result})


@app.route("/task", methods=["POST", "PUT", "DELETE", "PATCH"])
@require_admin
def task_method_error():
    return jsonify({"error": "Task management is located at /task/<task_name>"}), 405


if __name__ == "__main__":
    # Bind to 0.0.0.0 so Docker can expose it
    app.run(host="0.0.0.0", port=8000, debug=False)