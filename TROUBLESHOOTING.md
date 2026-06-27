# 🔧 Milvus Connection Troubleshooting Guide

## Problem: "Fail connecting to server on localhost:19530"

This error means the FastAPI app can't reach Milvus. Here are solutions in order:

### ✅ Solution 1: Restart Docker (Recommended)

```bash
cd /workspaces/missingperson/backend/engine

# Clean restart of all containers
bash restart_docker.sh

# Wait for output "✅ Milvus is ready!"
```

**Why this works**: Milvus can take 10-30 seconds to fully initialize. Restarting ensures:
- All containers are fresh
- Dependencies load in correct order (etcd → minio → milvus → postgres)
- Port 19530 is properly mapped and listening

### ✅ Solution 2: Manual Docker Restart (If script fails)

```bash
cd /workspaces/missingperson/backend/engine

# Stop all containers
docker-compose -f config/docker-compose.yml down

# Wait a moment
sleep 3

# Start in background
docker-compose -f config/docker-compose.yml up -d

# Wait 30 seconds for Milvus to fully start
sleep 30

# Check if Milvus is ready
docker exec milvus-standalone curl http://localhost:9091/healthz
```

Expected response: `string:ok` (HTTP 200)

### ✅ Solution 3: Check Container Logs

If Milvus still won't connect, check logs:

```bash
# View Milvus logs
docker logs milvus-standalone | tail -100

# View etcd logs (Milvus dependency)
docker logs milvus-etcd | tail -50

# View minio logs (Milvus dependency)
docker logs milvus-minio | tail -50
```

Look for error messages like:
- `ERROR` or `FAIL`
- `connection refused`
- `permission denied`

### ✅ Solution 4: Check Network Connectivity

```bash
# Test from inside container
docker exec milvus-standalone curl http://localhost:19530/

# Or from host machine
curl -v http://localhost:19530/

# If curl fails, try netstat
ss -tulpn | grep 19530  # Should show LISTEN on 0.0.0.0:19530
```

### ✅ Solution 5: Check .env Configuration

Verify `.env` file exists and has correct values:

```bash
cat .env
```

Should show:
```
MILVUS_HOST=localhost
MILVUS_PORT=19530
```

If missing, copy from `.env.example`:
```bash
cp .env.example .env
```

### ✅ Solution 6: Clear Everything and Restart

**⚠️ WARNING: This deletes all data in Milvus**

```bash
cd /workspaces/missingperson/backend/engine

# Stop and remove everything including volumes
docker-compose -f config/docker-compose.yml down -v

# Remove any orphaned containers
docker system prune -f

# Restart fresh
docker-compose -f config/docker-compose.yml up -d

# Wait 45 seconds for Milvus to fully initialize
sleep 45

# Verify health
docker-compose -f config/docker-compose.yml ps
```

All containers should show `healthy` (or at least no error status).

## Testing After Fix

Once Milvus is ready, test the connection:

```bash
# Start the FastAPI app (in new terminal)
python -m uvicorn src.app:app --reload --host 0.0.0.0 --port 8000

# In Swagger UI (http://localhost:8000/docs):
# 1. POST /milvus/init
# Expected response: 200 OK with "Milvus collection initialized"
```

## Common Issues & Solutions

| Issue | Cause | Solution |
|-------|-------|----------|
| `localhost:19530 refused` | Milvus not started | Run `restart_docker.sh` |
| `timeout: 30s` | Milvus too slow | Wait longer, don't force restart too quickly |
| `no such host` | Network issue | Check docker network: `docker network ls` |
| `port already in use` | Port 19530 occupied | `lsof -i :19530` then kill process |
| Containers keep restarting | Out of memory | Check: `docker stats` |

## Quick Debug Checklist

- [ ] `.env` file exists with `MILVUS_HOST=localhost` and `MILVUS_PORT=19530`
- [ ] `docker ps` shows all 4 containers: etcd, minio, milvus-standalone, postgres
- [ ] `docker logs milvus-standalone` shows no ERROR messages
- [ ] `curl http://localhost:9091/healthz` returns `string:ok`
- [ ] `ss -tulpn | grep 19530` shows port LISTENING
- [ ] FastAPI server starts without errors
- [ ] Can access `http://localhost:8000/docs` in browser

## Still Not Working?

1. Restart your machine/codespace
2. Check Docker daemon: `docker ps` should work
3. Check disk space: `df -h` (need ~5GB free)
4. Check Docker logs: `docker info`
5. Reinstall Docker components if needed

Reference: [Milvus Development Troubleshooting](../docs/MILVUS_SETUP.md)
