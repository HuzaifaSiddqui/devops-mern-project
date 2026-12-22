# Database tier: MongoDB
FROM mongo:latest

ENV MONGO_INITDB_DATABASE=devops_mid_db

# Data lives in /data/db (mounted as a named volume / PVC)
VOLUME ["/data/db"]

EXPOSE 27017
