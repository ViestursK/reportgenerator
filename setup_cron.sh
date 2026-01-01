#!/bin/bash
# Setup weekly cron job for Monday 9 AM

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_PATH=$(which python3)

# Create cron job entry
CRON_JOB="0 9 * * 1 cd $SCRIPT_DIR && $PYTHON_PATH weekly_automation.py >> automation.log 2>&1"

# Add to crontab
(crontab -l 2>/dev/null; echo "$CRON_JOB") | crontab -

echo "✓ Cron job installed!"
echo "  Runs every Monday at 9:00 AM"
echo "  Logs saved to: $SCRIPT_DIR/automation.log"
echo ""
echo "To view scheduled jobs:"
echo "  crontab -l"
echo ""
echo "To remove:"
echo "  crontab -e  # then delete the line"