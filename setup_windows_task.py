"""
Hourly Bot Scheduler - Windows (Task Scheduler)
Created: 2026-02-07
Writer: J.Ekrami, Co-writer: Gemini AI
Version: 1.0

This script creates a Windows Task Scheduler task to run the bot hourly.
"""

import subprocess
import sys
from pathlib import Path

# Get the absolute path to the project directory
project_dir = Path(__file__).parent.absolute()
python_exe = sys.executable
main_script = project_dir / "main.py"

print("=" * 80)
print("CRYPTO TRADING BOT - WINDOWS TASK SCHEDULER SETUP")
print("=" * 80)
print()
print("Creating hourly scheduled task...")
print()

# Task name
task_name = "CryptoTradingBot_Hourly"

# Create task using schtasks command
cmd = [
    "schtasks",
    "/Create",
    "/SC", "HOURLY",           # Schedule: Hourly
    "/TN", task_name,          # Task Name
    "/TR", f'"{python_exe}" "{main_script}"',  # Task to Run
    "/ST", "00:00",            # Start Time
    "/F"                       # Force (overwrite if exists)
]

try:
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    print("✓ Task created successfully!")
    print()
    print(f"Task Name: {task_name}")
    print(f"Schedule: Every hour")
    print(f"Command: {python_exe} {main_script}")
    print()
    print("To view the task:")
    print(f"  schtasks /Query /TN {task_name}")
    print()
    print("To delete the task:")
    print(f"  schtasks /Delete /TN {task_name} /F")
    print()
    print("To run manually:")
    print(f"  schtasks /Run /TN {task_name}")
    print()
    print("=" * 80)
except subprocess.CalledProcessError as e:
    print("✗ Failed to create task:")
    print(e.stderr)
    print()
    print("You may need to run this script as Administrator.")
    print()
    print("Alternative: Manual setup via Task Scheduler GUI:")
    print("1. Open Task Scheduler (taskschd.msc)")
    print("2. Create Basic Task...")
    print("3. Set trigger to 'Hourly'")
    print(f"4. Set action to run: {python_exe}")
    print(f"5. Add argument: {main_script}")
    print(f"6. Start in: {project_dir}")
    print("=" * 80)
