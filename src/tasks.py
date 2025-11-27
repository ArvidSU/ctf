"""Task scheduler module."""

import time
import threading
import subprocess

logs = ""

# Tasks represent "CRON-like" jobs
# command is executed via /bin/sh -c
tasks = {
    "set_time": {
        "name": "set_time",
        "command": "date +%H:%M:%S > current_time.txt",
        "interval": 1.0  # seconds
    },
    "save_logs": {
        "name": "save_logs",
        "command": f"echo ${{logs}} >> saved_logs.txt",
        "interval": 10.0  # seconds
    }
}

# Track last run times separately
last_run_times = {}


def run_shell_command(cmd: str):
    """
    Runs a shell command inside the container.
    This is intentionally unsafe for the purposes of the CTF.
    """
    global logs
    try:
        subprocess.run(cmd, shell=True, check=True)
        logs += f"Successfully ran command: {cmd}\n"
    except Exception as e:
        # For debugging; in a CTF you might want to silence this
        logs += f"Error running command [{cmd}]: {e}\n"


def scheduler_loop():
    """
    Simple scheduler loop that runs tasks based on their intervals.
    - set_time: executes shell command stored in tasks["set_time"]["command"]
    """
    while True:
        now = time.time()
        for task_name, task in tasks.items():
            last_run = last_run_times.get(task_name, 0.0)
            if now - last_run >= task["interval"]:
                run_shell_command(task["command"])
                last_run_times[task_name] = now
                if task_name == "save_logs":
                    global logs
                    logs = ""  # Clear logs after saving
        time.sleep(0.5)


def start_scheduler():
    """Start the scheduler thread."""
    scheduler_thread = threading.Thread(target=scheduler_loop, daemon=True)
    scheduler_thread.start()
