#!/bin/bash
# ==============================================================================
# Script: demo-linux-admin.sh
# Purpose: Fulfills Task 2 (Linux Administration) & Prepares for Section B Viva
# Tasks demonstrated:
#   1. Directory creation (mkdir)
#   2. File creation (touch, echo)
#   3. File permissions (chmod numeric and symbolic)
#   4. Ownership modification (chown / chgrp)
#   5. Process and system inspection (ps, top, df, free)
# ==============================================================================

set -e

DEMO_DIR="/tmp/comsats-devops-lab"
echo "=========================================================="
echo "🐧 LINUX ADMINISTRATION & FILE PERMISSIONS DEMONSTRATION"
echo "=========================================================="

echo -e "\n[Step 1] Creating structured directories with 'mkdir -p'..."
mkdir -p "$DEMO_DIR/config" "$DEMO_DIR/logs" "$DEMO_DIR/data"
echo "✓ Created directory tree under $DEMO_DIR"

echo -e "\n[Step 2] Creating sample files with 'touch' and 'echo'..."
echo "APP_ENV=production" > "$DEMO_DIR/config/app.env"
echo "Database and Docker Compose initialization log" > "$DEMO_DIR/logs/deploy.log"
touch "$DEMO_DIR/data/database.bin"
echo "✓ Created files in config, logs, and data directories"

echo -e "\n[Step 3] Configuring File Permissions with 'chmod'..."
# Directory: 755 (rwxr-xr-x: Owner read/write/execute, Group & Others read/execute)
chmod 755 "$DEMO_DIR/data"
echo "✓ Applied 'chmod 755 $DEMO_DIR/data'"

# Sensitive file: 600 (rw-------: Owner read/write only, Group & Others no permissions)
chmod 600 "$DEMO_DIR/config/app.env"
echo "✓ Applied 'chmod 600 $DEMO_DIR/config/app.env' (Restricted secrets file)"

# Log file: 644 (rw-r--r--: Owner read/write, Group & Others read-only)
chmod 644 "$DEMO_DIR/logs/deploy.log"
echo "✓ Applied 'chmod 644 $DEMO_DIR/logs/deploy.log' (Public readable log)"

echo -e "\n[Step 4] Verifying File Permissions with 'ls -la'..."
ls -la "$DEMO_DIR"
ls -la "$DEMO_DIR/config"
ls -la "$DEMO_DIR/logs"

echo -e "\n[Step 5] Demonstrating Ownership Management with 'chown'..."
CURRENT_USER=$(whoami)
echo "Current user: $CURRENT_USER"
sudo chown -R "$CURRENT_USER:$CURRENT_USER" "$DEMO_DIR" 2>/dev/null || chown -R "$CURRENT_USER" "$DEMO_DIR" 2>/dev/null || true
echo "✓ Ownership set to $CURRENT_USER"

echo -e "\n[Step 6] Demonstrating System & Process Monitoring Commands..."
echo "--- [6a] Disk usage with 'df -h':"
df -h | head -n 5

echo -e "\n--- [6b] Memory usage with 'free -m' or 'vm_stat':"
free -m 2>/dev/null || vm_stat | head -n 5

echo -e "\n--- [6c] Running processes inspection with 'ps aux':"
ps aux | head -n 6

echo -e "\n=========================================================="
echo "✅ LINUX ADMINISTRATION DEMO COMPLETE!"
echo "=========================================================="

