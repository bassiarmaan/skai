# Skai

This repo contains:

- **Flask web API** (deployed on Render) – skin tone analysis + product matching at `POST /analyze`. The mobile app calls this with `Accept: application/json`.
- **Next.js app** – optional local UI and API at `/api/skin` (Replicate + sharp).

---

## Next.js app (local)

This is a [Next.js](https://nextjs.org) project.

### Run locally

```bash
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

### Skin Tone Hex Extractor (Next.js)

- Upload a face photo
- Server calls Replicate `fermatresearch/bisenet-faces` to get a face parsing mask
- Keeps skin class and computes mean RGB; returns hex (e.g. `#c48f76`)

**Setup:** Add `REPLICATE_API_TOKEN` to `.env.local`.

---

## Flask API (deployed on Render)

# Skin Tone Classifier - Web API & Product Matching

A production-ready Flask web API for skin tone classification with intelligent concealer product matching. This project extends the [Skin Tone Classifier library](https://github.com/ChenglongMa/SkinToneClassifier) to provide a RESTful API that not only detects skin tones from images but also recommends matching concealer products.

## ✨ Features

- 🎯 **Skin Tone Detection**: Automatically detects faces and analyzes skin tones using scientific color palettes
- 🛍️ **Product Matching**: Matches detected skin tones to concealer products with exact SKU-specific URLs
- 💡 **Smart Recommendations**: Provides both exact matches and lighter shade recommendations (perfect for concealer application)
- 🌐 **RESTful API**: Clean JSON API endpoints for easy integration
- 🚀 **Production Ready**: Deployed and optimized for cloud platforms (Render, Heroku, Railway)
- 🎨 **Framer Integration**: Ready-to-use React component for Framer websites
- 📊 **Multiple Palettes**: Supports PERLA, Yadon-Ostfeld, PRODER, and custom color palettes

## Mobile app: what to call

- **URL:** `POST https://skai-vmn7.onrender.com/analyze`
- **Header:** `Accept: application/json`
- **Body:** `multipart/form-data` with field **`image`** (JPEG or PNG)

Response: JSON with `hex`, `mean` (r, g, b), `pixels` (and product match data). See `docs/FLASK_ANALYZE_JSON.md` to add JSON support to `/analyze` if needed.

## 🚀 Quick Start

### For Web Developers

#### Option 1: Use the Deployed API

The API is already deployed and ready to use. Make a request:

```bash
curl -X POST https://your-api.onrender.com/api/analyze_base64 \
  -H "Content-Type: application/json" \
  -d '{"image": "data:image/png;base64,iVBORw0KGgo..."}'
```

#### Option 2: Deploy Your Own

See [Deployment](#deployment) section below.

#### Option 3: Run Locally

```bash
pip install -r requirements-web.txt
python src/webapp/app.py
```

Visit `http://localhost:8000` to see the demo interface.

## 📋 API Endpoints

### POST `/analyze`

- **Browser:** multipart form with `image` → returns HTML results page.
- **Mobile/API:** same request with **`Accept: application/json`** → server should return JSON: `hex`, `mean`, `pixels` (see `docs/FLASK_ANALYZE_JSON.md`).

### POST `/api/analyze_base64`

Analyze from base64 image. See full README below for response shape and product matching.

## 🏗️ Project structure

- `src/app/` – Next.js app and `/api/skin` (Node)
- `src/webapp/` – Flask app (Python), deployed on Render
- `docs/` – Xcode prompt, Flask JSON guide

## 🚀 Deployment (Flask on Render)

1. Connect this GitHub repo to Render as a Web Service.
2. **Build:** `pip install -r requirements-web.txt`
3. **Start:** `gunicorn src.webapp.wsgi:application`
4. Set `REPLICATE_API_TOKEN` (and any other env vars) in Render.

---

**Made with ❤️ for inclusive beauty technology**
