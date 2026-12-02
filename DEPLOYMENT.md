# UpHealth Deployment Guide

UpHealth consists of three deployable services:
1. **Frontend (`nextjs/`)** — Next.js 15 web application -> **Render (`uphealth-web`) or Vercel**
2. **Auth & History API (`backend/server.js`)** — Express.js + MongoDB Atlas -> **Render (`uphealth-auth`) or Railway**
3. **AI & ML Prediction API (`backend/fastapi_app.py`)** — Python FastAPI + Scikit-learn/XGBoost + Gemini -> **Render (`uphealth-ai`) or Railway**

---

## 1. Deploy All 3 Services Together on Render (Easiest — One Blueprint)

1. Push your changes to GitHub.
2. In Render, click **New -> Blueprint** and select this repository. Render will detect `render.yaml` and create all three services (`uphealth-auth`, `uphealth-ai`, and `uphealth-web`) with service URLs and CORS pre-wired.
3. Provide only the two secret environment variables when prompted:
   - **`uphealth-auth`**:
     - `MONGODB_URI`: Your MongoDB Atlas connection string
   - **`uphealth-ai`**:
     - `GEMINI_API_KEY`: Your Google Gemini API key
4. Wait for all three services to build and pass health checks, then open your **`uphealth-web`** URL.

### Option B: Railway (Two Services from `backend/`)
Because `backend/` contains both Node.js and Python files, deploy two separate services pointing to the same repository with **Root Directory = `backend`** and explicit Dockerfile paths:

1. **Service 1: Express Auth API**
   - Root Directory: `backend`
   - Dockerfile Path: `Dockerfile.express`
   - Environment Variables:
     - `NODE_ENV=production`
     - `MONGODB_URI=<your-mongodb-atlas-uri>`
     - `JWT_SECRET=<strong-random-secret>`
     - `FRONTEND_URL=<your-vercel-url>`
     - `ALLOW_VERCEL_PREVIEWS=true`
     - `FASTAPI_BASE_URL=<public-or-private-url-of-service-2>`

2. **Service 2: FastAPI ML & AI API**
   - Root Directory: `backend`
   - Dockerfile Path: `Dockerfile.fastapi`
   - Environment Variables:
     - `GEMINI_API_KEY=<your-gemini-api-key>`
     - `FRONTEND_URL=<your-vercel-url>`
     - `ALLOW_VERCEL_PREVIEWS=true`

3. Generate a public domain for each Railway service under **Settings -> Networking**.

---

## 2. Deploy the Frontend on Vercel

1. In Vercel, click **Add New -> Project** and import your GitHub repository.
2. Set **Root Directory** to `nextjs`.
3. Add **Environment Variables**:
   - `NEXT_PUBLIC_EXPRESS_URL` = your deployed Express Auth URL (e.g. `https://uphealth-auth.onrender.com`)
   - `NEXT_PUBLIC_FASTAPI_URL` = your deployed FastAPI AI URL (e.g. `https://uphealth-ai.onrender.com`)
4. Click **Deploy**.

---

## 3. Finalize CORS & Security

1. Copy your live Vercel URL (e.g. `https://your-app.vercel.app`) and set `FRONTEND_URL` on **both** `uphealth-auth` and `uphealth-ai`.
2. Ensure `MONGODB_URI`, `JWT_SECRET`, and `GEMINI_API_KEY` are set in your hosting provider's secret manager (and rotate any credentials that were previously committed in `backend/config/database.js`).
