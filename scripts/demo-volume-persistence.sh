#!/bin/bash
# ==============================================================================
# Script: demo-volume-persistence.sh
# Purpose: Fulfills Task 4: "Create a named volume and demonstrate data
#          persistence after container recreation."
# ==============================================================================

set -e

API_URL="http://localhost/api/items"
VOLUME_NAME="mern_final_mongo_data"
TEST_RECORD="Volume Persistence Test Record - $(date +%s)"

echo "=========================================================="
echo "📦 DOCKER NAMED VOLUME & DATA PERSISTENCE DEMO"
echo "=========================================================="

echo -e "\n[Step 1] Inspecting Docker Named Volume '$VOLUME_NAME'..."
if docker volume inspect "$VOLUME_NAME" > /dev/null 2>&1; then
    echo "✓ Volume '$VOLUME_NAME' exists:"
    docker volume inspect "$VOLUME_NAME" | grep -E '"Name"|"Mountpoint"'
else
    echo "⚠️ Volume '$VOLUME_NAME' not found yet. Creating it via docker volume create..."
    docker volume create "$VOLUME_NAME"
fi

echo -e "\n[Step 2] Verifying running containers with 'docker compose ps'..."
docker compose ps

echo -e "\n[Step 3] Adding a new record to MongoDB via Backend REST API..."
echo "Inserting test item: '$TEST_RECORD'..."
INSERT_RESPONSE=$(curl -s -X POST -H "Content-Type: application/json" \
  -d "{\"title\": \"$TEST_RECORD\", \"description\": \"Created to test Docker named volume persistence across container recreations.\"}" \
  "$API_URL")

echo "Server response: $INSERT_RESPONSE"

echo -e "\n[Step 4] Confirming record is present in database..."
curl -s "$API_URL" | grep "$TEST_RECORD" && echo "✓ Item verified in active database!"

echo -e "\n=========================================================="
echo "⚠️  [Step 5] DESTROYING CONTAINERS WITH 'docker compose down'..."
echo "=========================================================="
docker compose down

echo -e "\nVerifying containers have been completely removed:"
docker ps --filter "name=mern"

echo -e "\n[Step 6] Confirming Docker Named Volume '$VOLUME_NAME' STILL PERSISTS on host:"
docker volume ls | grep "$VOLUME_NAME"
echo "✓ Volume is safe and was NOT deleted!"

echo -e "\n=========================================================="
echo "🔄 [Step 7] RECREATING BRAND NEW CONTAINERS WITH 'docker compose up -d'..."
echo "=========================================================="
docker compose up -d

echo -e "\nWaiting 8 seconds for MongoDB and Node backend to initialize..."
sleep 8

echo -e "\n[Step 8] PROOF OF PERSISTENCE: Querying database from the NEW container..."
PERSISTED_CHECK=$(curl -s "$API_URL")

echo "Current items in database:"
echo "$PERSISTED_CHECK"

if echo "$PERSISTED_CHECK" | grep -q "$TEST_RECORD"; then
    echo -e "\n=========================================================="
    echo "🎉 SUCCESS: DATA PERSISTENCE PROVEN!"
    echo "The record survived container destruction and recreation!"
    echo "Volume mount point safely preserved all MongoDB database files."
    echo "=========================================================="
else
    echo -e "\n❌ ERROR: Data was not found. Please check volume mounting configuration."
    exit 1
fi

