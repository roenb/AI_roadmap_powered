### How to trigger a **fresh new AI Pod** in **dev mode** (exactly like production does)

In production, when a user logs in → the **Gateway** spins up a brand-new, isolated `ai-pod` just for that session.

In **local dev**, you have two ways to get the **exact same behavior**:

| Method                                            | When to use                                                                 | How to trigger a new pod              |
| ------------------------------------------------- | --------------------------------------------------------------------------- | ------------------------------------- |
| **1. Real session flow (recommended)**            | You want to test the **full login → pod allocation → dynamic routing** flow | Just log in normally via the frontend |
| **2. Manual "force new pod" (for quick testing)** | You just want a fresh pod **right now**, without logging out/in             | Run one command (see below)           |

### Method 1 – Real session flow (this is what production does)

1. Make sure these services are running:
   ```bash
   docker compose up gateway redis caddy frontend
   ```
2. Open browser → `http://localhost` (or `http://localhost:3045`)
3. Click any **Login with email magic link** (or use dev bypass)
4. → Gateway receives `/verify-slug` → calls the pod orchestrator → starts a **brand-new `ai-pod-NNNNN` container**
5. You will see in logs:
   ```log
   gateway  | Creating new session ... for user@example.com
   gateway  | Allocating new AI pod in region: cloud
   ai-pod-abc123  | Starting Ollama server...
   ai-pod-abc123  | Pulling llama3.2:1b ...
   ```

→ From now on, **all your `/api/roadmap`, `/api/checkup`, LLM calls** go to this **private pod**.

### Method 2 – Instantly spawn a fresh pod (dev cheat)

Run this one-liner — it does exactly what the Gateway does internally:

```bash
# This creates a completely fresh, isolated pod just like production
curl -X POST http://localhost:8001/api/session/verify-slug \
  -H "Content-Type: application/json" \
  -d '{
    "email": "dev@test.local",
    "code": "999999",
    "user_slug": "dev"
  }'
```

You’ll get a response like:

```json
{
  "status": "ok",
  "token": "eyJhbGciOi...",
  "region": "cloud",
  "session": {
    "session_id": "a1b2c3d4-...",
    "backend_base_url": "http://localhost:8002",
    "region": "local"
  }
}
```

→ A brand-new container named something like `ai-pod-a1b2c3d4` instantly starts  
→ Frontend automatically switches all traffic to it (thanks to `setSessionBases()` in AuthContext)

### Bonus: See all currently running pods

```bash
docker ps --filter "name=ai-pod"
```

### Bonus: Kill and restart a specific pod (for testing cleanup)

```bash
# List them
docker ps --filter "name=ai-pod" --format "table {{.Names}}\t{{.Ports}}"

# Kill one
docker kill ai-pod-a1b2c3d4

# Next login → automatically spawns a new one
```

### TL;DR – In dev, just do this to get a fresh pod every time:

```bash
# 1. Start everything
docker compose up --build

# 2. Open http://localhost and log in → new pod auto-created
# OR force it instantly:
curl -X POST http://localhost:8001/api/session/verify-slug \
  -d '{"email":"me@dev.local","code":"999999","user_slug":"dev"}' -H "Content-Type: application/json"
```

That’s exactly how it works in production — zero difference in dev now. You’re fully unblocked.
