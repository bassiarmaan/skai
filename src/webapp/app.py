from __future__ import annotations

import os
import tempfile
from typing import List, Dict, Any

from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS

# Ensure stone package is importable when running directly
import sys
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC_DIR = os.path.join(PROJECT_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from stone.api import process  # type: ignore
from webapp.product_matcher import find_product_match  # type: ignore


app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10MB upload cap for safety


INDEX_HTML = """
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Skin Tone Hex Detector</title>
    <style>
      body { font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; margin: 2rem; }
      .card { max-width: 720px; margin: 0 auto; padding: 24px; border: 1px solid #e5e7eb; border-radius: 12px; box-shadow: 0 2px 12px rgba(0,0,0,0.06); }
      .row { display: flex; gap: 16px; align-items: center; flex-wrap: wrap; }
      .swatch { width: 48px; height: 48px; border-radius: 8px; border: 1px solid rgba(0,0,0,0.1); }
      .result { margin-top: 16px; padding: 12px; background: #f8fafc; border: 1px solid #e5e7eb; border-radius: 8px; }
      .muted { color: #6b7280; }
      button { background: #111827; color: white; padding: 10px 16px; border: 0; border-radius: 8px; cursor: pointer; }
      button:disabled { background: #9ca3af; cursor: not-allowed; }
      input[type=file] { padding: 12px; border: 1px dashed #cbd5e1; border-radius: 8px; width: 100%; }
    </style>
  </head>
  <body>
    <div class="card">
      <h2>Skin Tone Hex Detector</h2>
      <p class="muted">Upload a face photo. We'll analyze it and return the detected skin tone hex code.</p>
      <form method="post" action="/analyze" enctype="multipart/form-data">
        <div class="row">
          <input type="file" name="image" accept="image/*" required>
          <button type="submit">Analyze</button>
        </div>
      </form>
      {% if error %}
      <div class="result" style="border-color:#ef4444;background:#fef2f2;">
        <strong style="color:#991b1b;">Error:</strong> {{ error }}
      </div>
      {% endif %}
      {% if results %}
      <div class="result">
        <h3 style="margin:0 0 8px 0;">Detected Skin Tone</h3>
        <div class="row">
          <div class="swatch" style="background: {{ results.primary_hex }}"></div>
          <code>{{ results.primary_hex }}</code>
        </div>
        {% if results.all_faces %}
          <div style="margin-top:12px;">
            <div class="muted">All detected faces:</div>
            <div class="row" style="margin-top:8px;">
              {% for face in results.all_faces %}
                <div style="display:flex;align-items:center;gap:8px;padding:6px 10px;border:1px solid #e5e7eb;border-radius:8px;">
                  <div class="swatch" style="width:20px;height:20px;background: {{ face.skin_tone }}"></div>
                  <code>{{ face.skin_tone }}</code>
                  <span class="muted">(label {{ face.tone_label }}, accuracy {{ face.accuracy }})</span>
                </div>
              {% endfor %}
            </div>
          </div>
        {% endif %}
        {% if results.product_match %}
          <div style="margin-top:16px;padding-top:16px;border-top:1px solid #e5e7eb;">
            <h3 style="margin:0 0 12px 0;">Recommended Products</h3>
            
            <!-- Matched Shade -->
            <div style="margin-bottom:16px;padding:12px;background:#ffffff;border:1px solid #e5e7eb;border-radius:8px;">
              <div style="font-weight:600;margin-bottom:8px;color:#6b7280;font-size:0.875rem;">MATCH</div>
              <div><strong>{{ results.product_match.brandName }} - {{ results.product_match.productName }}</strong></div>
              <div class="muted">Shade: {{ results.product_match.shadeName }}</div>
              <div class="muted">Price: {{ results.product_match.price }}</div>
              <div style="margin-top:8px;">
                <a href="{{ results.product_match.url }}" target="_blank" style="color:#2563eb;text-decoration:none;">View Product →</a>
              </div>
            </div>
            
            <!-- Lighter Shade (for concealer) -->
            {% if results.product_match.lighterShade %}
            <div style="padding:12px;background:#f0f9ff;border:1px solid #bae6fd;border-radius:8px;">
              <div style="font-weight:600;margin-bottom:8px;color:#0369a1;font-size:0.875rem;">1 SHADE LIGHTER (RECOMMENDED FOR CONCEALER)</div>
              <div><strong>{{ results.product_match.lighterShade.brandName }} - {{ results.product_match.lighterShade.productName }}</strong></div>
              <div class="muted">Shade: {{ results.product_match.lighterShade.shadeName }}</div>
              <div class="muted">Price: {{ results.product_match.lighterShade.price }}</div>
              <div style="margin-top:8px;">
                <a href="{{ results.product_match.lighterShade.url }}" target="_blank" style="color:#2563eb;text-decoration:none;">View Product →</a>
              </div>
            </div>
            {% endif %}
          </div>
        {% endif %}
      </div>
      {% endif %}
    </div>
  </body>
</html>
"""


def extract_results(record: Dict[str, Any]) -> Dict[str, Any]:
    faces: List[Dict[str, Any]] = record.get("faces", []) or []
    if not faces:
        return {
            "primary_hex": None,
            "all_faces": [],
            "product_match": None,
        }
    # Choose the first detected face as primary
    primary = faces[0]
    primary_hex = primary.get("skin_tone")
    
    # Find matching product for the primary hex code
    product_match = None
    if primary_hex:
        try:
            product_match = find_product_match(primary_hex)
        except Exception as e:
            # Log error but don't fail the request
            import logging
            logging.getLogger(__name__).error(f"Error finding product match: {e}")
    
    return {
        "primary_hex": primary_hex,
        "all_faces": [
            {
                "skin_tone": f.get("skin_tone"),
                "tone_label": f.get("tone_label"),
                "accuracy": f.get("accuracy"),
                "dominant_colors": [c.get("color") for c in f.get("dominant_colors", [])],
            }
            for f in faces
        ],
        "product_match": product_match,
    }


@app.get("/")
def index():
    return render_template_string(INDEX_HTML)


@app.post("/analyze")
def analyze():
    if "image" not in request.files:
        return render_template_string(INDEX_HTML, error="No file uploaded"), 400
    file = request.files["image"]
    if file.filename == "":
        return render_template_string(INDEX_HTML, error="Empty filename"), 400

    suffix = os.path.splitext(file.filename)[1] or ".png"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        file.save(tmp.name)
        tmp_path = tmp.name

    try:
        result = process(
            tmp_path,
            image_type="color",
            tone_palette="yadon-ostfeld",
            tone_labels=None,
            convert_to_black_white=False,
            n_dominant_colors=2,
            new_width=250,
            scale=1.1,
            min_nbrs=5,
            min_size=(90, 90),
            threshold=0.15,
            return_report_image=False,
        )
        if "message" in result:
            return render_template_string(INDEX_HTML, error=result["message"])  # invalid image

        extracted = extract_results(result)
        if not extracted["primary_hex"]:
            return render_template_string(INDEX_HTML, error="No face detected. Try another photo.")

        return render_template_string(INDEX_HTML, results=extracted)
    finally:
        try:
            os.remove(tmp_path)
        except Exception:
            pass


@app.post("/api/analyze")
def api_analyze():
    if "image" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
    file = request.files["image"]
    # Query params (tuning)
    palette = request.args.get("palette")  # perla | monk | yadon-ostfeld | proder
    try:
        threshold = float(request.args.get("t", 0.15))
    except Exception:
        threshold = 0.15
    try:
        scale = float(request.args.get("scale", 1.1))
    except Exception:
        scale = 1.1
    try:
        min_nbrs = int(request.args.get("nbrs", 5))
    except Exception:
        min_nbrs = 5
    try:
        minw = int(request.args.get("minw", 90))
        minh = int(request.args.get("minh", 90))
    except Exception:
        minw, minh = 90, 90
    try:
        new_width = int(request.args.get("w", 250))
    except Exception:
        new_width = 250
    try:
        n_colors = int(request.args.get("n_colors", 2))
    except Exception:
        n_colors = 2
    suffix = os.path.splitext(file.filename)[1] or ".png"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        file.save(tmp.name)
        tmp_path = tmp.name
    try:
        result = process(
            tmp_path,
            image_type="color",
            tone_palette=palette or "yadon-ostfeld",
            tone_labels=None,
            n_dominant_colors=n_colors,
            new_width=new_width,
            scale=scale,
            min_nbrs=min_nbrs,
            min_size=(minw, minh),
            threshold=threshold,
        )
        if "message" in result:
            return jsonify({"error": result["message"]}), 400
        extracted = extract_results(result)
        # Include tuning echo for debugging/comparisons
        return jsonify({
            **extracted,
            "params": {
                "palette": palette or "perla",
                "threshold": threshold,
                "scale": scale,
                "min_nbrs": min_nbrs,
                "min_size": [minw, minh],
                "new_width": new_width,
                "n_colors": n_colors,
            },
        })
    finally:
        try:
            os.remove(tmp_path)
        except Exception:
            pass


@app.post("/api/analyze_base64")
def api_analyze_base64():
    data = request.get_json(silent=True) or {}
    b64 = data.get("image")
    if not b64:
        return jsonify({"error": "Missing 'image' base64 data"}), 400
    import base64, io
    from PIL import Image

    try:
        if b64.startswith("data:"):
            b64 = b64.split(",", 1)[1]
        img_bytes = base64.b64decode(b64)
        pil = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        suffix = ".png"
        import tempfile
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            pil.save(tmp.name, format="PNG")
            tmp_path = tmp.name
        try:
            result = process(tmp_path, image_type="color", tone_palette="yadon-ostfeld", tone_labels=None)
            if "message" in result:
                return jsonify({"error": result["message"]}), 400
            return jsonify(extract_results(result))
        finally:
            try:
                os.remove(tmp_path)
            except Exception:
                pass
    except Exception as e:
        return jsonify({"error": f"Invalid base64 image: {e}"}), 400


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)


