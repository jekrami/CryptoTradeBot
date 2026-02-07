"""
Hourly Bot Scheduler - Linux/Mac (cron)
Created: 2026-02-07
Writer: J.Ekrami, Co-writer: Gemini AI
Version: 1.0

This script helps set up hourly execution using cron.
"""

import subprocess
import sys
from pathlib import Path

# Get the absolute path to the project directory
project_dir = Path(__file__).parent.absolute()

# Cron entry (edit with: crontab -e)
cron_entry = f"""
# Crypto Trading Bot - Runs every hour
0 * * * * cd {project_dir} && /usr/bin/python3 {project_dir}/main.py >> {project_dir}/logs/cron.log 2>&1
"""

print("=" * 80)
print("CRYPTO TRADING BOT - CRON SCHEDULER SETUP")
print("=" * 80)
print()
print("To run the bot every hour on Linux/Mac, add this to crontab:")
print()
print(cron_entry)
print()
print("Steps:")
print("1. Open crontab editor:")
print("   crontab -e")
print()
print("2. Add the above line to run every hour")
print()
print("3. Save and exit")
print()
print("Other useful schedules:")
print("  Every 4 hours:  0 */4 * * *")
print("  Every 6 hours:  0 */6 * * *")
print("  Every day at 9AM: 0 9 * * *")
print()
print("To view current crontab:")
print("  crontab -l")
print()
print("To remove all cron jobs:")
print("  crontab -r")
print("=" * 80)
