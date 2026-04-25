# Deploying Discoverse AI to Render — step by step

This guide takes you from zero to a live production backend at
`https://discoverse-api.onrender.com` with Postgres, Redis, Weaviate, and
all four agents working.

> **Time required:** ~30 minutes
> **Cost:** ~$25/mo to start (Render Standard $25 + Postgres Basic free → $7 + Redis free → $10 + Weaviate Cloud sandbox free)

---

## Prerequisites

1. A **Render account** → https://render.com (free signup)
2. A **GitHub account** with this backend pushed to a repo
3. At least one AI provider API key:
   - **OpenAI** → https://platform.openai.com/api-keys
   - **Google AI Studio** → https://aistudio.google.com/apikey  ← *recommended, has free tier*
   - **Anthropic** → https://console.anthropic.com/

---

## Step 1 — Push this backend to GitHub

```bash
cd discoverse-backend
git init
git add .
git commit -m "Initial Discoverse AI backend"
git branch -M main
# Create an empty repo on github.com first, then:
git remote add origin https://github.com/YOUR_USERNAME/discoverse-backend.git
git push -u origin main
```

---

## Step 2 — Create a Weaviate Cloud cluster (long-term memory)

Render does not offer Weaviate, so we use Weaviate Cloud's free sandbox.

1. Sign up at https://console.weaviate.cloud
2. Click **Create cluster** → choose **Sandbox (Free)** → name it `discoverse`
3. Wait ~2 minutes for provisioning
4. Copy the **REST endpoint** (e.g. `https://discoverse-xyz.weaviate.network`)
5. Go to **API Keys** → create one → copy it

Save these — you'll paste them into Render in step 4.

---

## Step 3 — Deploy with Render Blueprint

The `render.yaml` in this repo defines the entire stack.

1. In Render dashboard click **New → Blueprint**
2. Connect your GitHub account → select the `discoverse-backend` repo
3. Render reads `render.yaml` and shows you what will be created:
   - `discoverse-api` — Web Service (Docker, Standard plan)
   - `discoverse-redis` — Key-Value (Starter plan)
   - `discoverse-db` — Postgres 16 (Basic plan)
4. Click **Apply**

Render starts building. The first build takes ~8–10 minutes (Playwright
downloads Chromium).

---

## Step 4 — Set the secret environment variables

While the build runs, open the **discoverse-api** service → **Environment** tab.

You'll see several variables marked **"sync: false"** — these need values:

| Variable | Value |
|---|---|
| `WEAVIATE_URL` | from step 2 (e.g. `https://discoverse-xyz.weaviate.network`) |
| `WEAVIATE_API_KEY` | from step 2 |
| `OPENAI_API_KEY` | your OpenAI key (or leave blank) |
| `GOOGLE_API_KEY` | your Google AI Studio key (or leave blank) |
| `ANTHROPIC_API_KEY` | your Anthropic key (or leave blank) |
| `CORS_ORIGINS` | `["https://YOUR-FRONTEND.lovable.app"]` (JSON array) |

`JWT_SECRET`, `DATABASE_URL`, and `REDIS_URL` are filled in automatically by
the blueprint — **don't touch them**.

Click **Save Changes** → Render redeploys.

---

## Step 5 — Verify the deployment

When the deploy finishes (green dot), visit:

```
https://discoverse-api.onrender.com/health
→ {"status":"ok","name":"Discoverse AI Backend"}

https://discoverse-api.onrender.com/docs
→ Interactive Swagger UI for every endpoint
```

Test the full flow:

```bash
# 1. Sign up
curl -X POST https://discoverse-api.onrender.com/api/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"hunter22"}'

# Copy the access_token from the response, then:

# 2. Stream a chat
curl -N -X POST https://discoverse-api.onrender.com/api/chat/stream \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message":"Hello!","agent":"assistant"}'
```

You should see SSE events streaming back (`meta`, `plan`, `step`, `delta`, `done`).

---

## Step 6 — Connect the Lovable frontend

In your Lovable project:

1. Add a runtime secret `BACKEND_URL` = `https://discoverse-api.onrender.com`
2. Edit `src/lib/useChatStream.ts` — replace the Lovable Edge function call with:

```ts
const res = await fetch(`${import.meta.env.VITE_BACKEND_URL}/api/chat/stream`, {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
    Authorization: `Bearer ${localStorage.getItem("discoverse_token")}`,
  },
  body: JSON.stringify({ message, agent, model, conversation_id }),
});
```

3. Replace the Supabase auth screens with calls to `/api/auth/signup` and `/api/auth/login` — store the returned `access_token` in `localStorage`.

---

## Limitations of this Render setup

The Builder agent's **Docker sandbox tool** requires Docker-in-Docker, which Render's web services don't allow. You have two options:

- **Option A — Disable the sandbox on Render** (default): the Builder agent still generates code, just doesn't auto-execute it. Set `DISABLE_SANDBOX=true` in env vars.
- **Option B — Move sandbox to a separate VM**: provision a small DigitalOcean / Hetzner VM with Docker installed, expose it as an internal service, and point `SANDBOX_URL` at it. Ask me to generate this microservice when you're ready.

Everything else (Playwright browser, LLM router, agents, memory, artifacts) works fine on Render.

---

## Scaling checklist

| When you hit… | Do this |
|---|---|
| > 50 concurrent chats | Upgrade Render plan to **Pro** ($85/mo, 4 GB RAM) |
| > 10k memories | Upgrade Weaviate Cloud to a paid tier |
| Postgres > 1 GB | Upgrade to Render Postgres **Standard** plan |
| Need autoscaling | Migrate to **GKE/EKS** — ask me for Helm charts |
| Need <100ms latency in EU | Add a second Render region + Cloudflare in front |

---

## Troubleshooting

**`502 Bad Gateway` after deploy** — Playwright still installing chromium. Wait 5 minutes.

**Chat stream returns `RuntimeError: ... not configured`** — you forgot to set the LLM API key for the model that agent defaults to. Either set the key or change the default in env (e.g. `MODEL_RESEARCH=gpt-5-mini` if you only have OpenAI).

**Weaviate connection errors** — make sure `WEAVIATE_URL` includes the scheme (`https://`) and your API key has read+write permissions.

**`docker: command not found`** in Builder agent — expected on Render. See *Limitations* above.

**Cold starts > 30s** — Render free/starter plans sleep. Use the **Standard** plan ($25/mo) for always-on.

---

Built by **Rhinoes Innovation Labs** for **Discoverse AI**.
