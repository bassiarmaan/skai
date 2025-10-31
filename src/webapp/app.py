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


INDEX_HTML = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Skin Tone Analyzer | Find Your Perfect Match</title>
    <style>
      * { margin: 0; padding: 0; box-sizing: border-box; }
      :root {
        --primary: #60a5fa; --primary-dark: #3b82f6; --secondary: #7dd3fc;
        --accent: #38bdf8; --success: #10b981; --error: #ef4444;
        --bg: linear-gradient(135deg, #93c5fd 0%, #bfdbfe 50%, #dbeafe 100%);
        --card-bg: rgba(255, 255, 255, 0.98); --text-primary: #1e3a8a;
        --text-secondary: #3b82f6; --border: rgba(59, 130, 246, 0.2);
        --shadow: 0 20px 25px -5px rgba(59, 130, 246, 0.15), 0 10px 10px -5px rgba(59, 130, 246, 0.1);
        --shadow-lg: 0 25px 50px -12px rgba(59, 130, 246, 0.25);
      }
      body {
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Oxygen', 'Ubuntu', 'Cantarell', sans-serif;
        background: var(--bg); min-height: 100vh; padding: 2rem 1rem; line-height: 1.6; color: var(--text-primary);
      }
      .container { max-width: 900px; margin: 0 auto; }
      .header { text-align: center; margin-bottom: 3rem; animation: fadeInDown 0.6s ease-out; }
      .header h1 {
        font-size: 2.5rem; font-weight: 800;
        background: linear-gradient(135deg, #3b82f6 0%, #60a5fa 50%, #7dd3fc 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        background-clip: text; margin-bottom: 0.5rem; letter-spacing: -0.02em;
      }
      .header p { font-size: 1.125rem; color: rgba(30, 58, 138, 0.8); font-weight: 300; }
      .card {
        background: var(--card-bg); backdrop-filter: blur(10px); border-radius: 24px;
        padding: 2.5rem; box-shadow: var(--shadow-lg); margin-bottom: 2rem;
        animation: fadeInUp 0.6s ease-out; border: 1px solid rgba(255, 255, 255, 0.2);
      }
      .upload-section { text-align: center; }
      .upload-label {
        display: block; cursor: pointer; padding: 3rem 2rem;
        border: 3px dashed rgba(96, 165, 250, 0.4); border-radius: 16px;
        background: linear-gradient(135deg, rgba(96, 165, 250, 0.08) 0%, rgba(125, 211, 252, 0.08) 100%);
        transition: all 0.3s ease; position: relative; overflow: hidden;
      }
      .upload-label:hover {
        border-color: var(--primary);
        background: linear-gradient(135deg, rgba(96, 165, 250, 0.15) 0%, rgba(125, 211, 252, 0.15) 100%);
        transform: translateY(-2px); box-shadow: var(--shadow);
      }
      .upload-label::before { content: '📸'; font-size: 3rem; display: block; margin-bottom: 1rem; }
      .upload-label input[type="file"] {
        position: absolute; opacity: 0; width: 100%; height: 100%; cursor: pointer;
      }
      .upload-text { font-size: 1.125rem; font-weight: 600; color: var(--text-primary); margin-bottom: 0.5rem; }
      .upload-hint { font-size: 0.875rem; color: var(--text-secondary); }
      button {
        background: linear-gradient(135deg, var(--primary) 0%, var(--primary-dark) 100%);
        color: white; padding: 1rem 2.5rem; border: none; border-radius: 12px;
        font-size: 1rem; font-weight: 600; cursor: pointer; transition: all 0.3s ease;
        box-shadow: 0 4px 6px -1px rgba(59, 130, 246, 0.4); margin-top: 1.5rem;
      }
      button:hover:not(:disabled) {
        transform: translateY(-2px); box-shadow: 0 10px 15px -3px rgba(59, 130, 246, 0.5);
      }
      button:active:not(:disabled) { transform: translateY(0); }
      button:disabled { opacity: 0.6; cursor: not-allowed; transform: none; }
      .error-box {
        padding: 1.25rem 1.5rem;
        background: linear-gradient(135deg, #fee2e2 0%, #fecaca 100%);
        border-left: 4px solid var(--error); border-radius: 12px; margin-bottom: 1.5rem;
        animation: shake 0.5s ease;
      }
      .error-box strong { color: #991b1b; font-weight: 600; }
      .result-section { animation: fadeIn 0.8s ease-out; }
      .skin-tone-display {
        background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
        border-radius: 20px; padding: 2rem; margin-bottom: 2rem; border: 1px solid var(--border);
      }
      .skin-tone-title {
        font-size: 1.25rem; font-weight: 700; margin-bottom: 1.5rem; color: var(--text-primary);
        display: flex; align-items: center; gap: 0.5rem;
      }
      .skin-tone-title::before { content: '🎨'; font-size: 1.5rem; }
      .swatch-container { display: flex; align-items: center; gap: 1.5rem; flex-wrap: wrap; }
      .swatch-large {
        width: 100px; height: 100px; border-radius: 20px; border: 4px solid white;
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.15); transition: transform 0.3s ease;
      }
      .swatch-large:hover { transform: scale(1.05) rotate(5deg); }
      .hex-code {
        font-size: 1.5rem; font-weight: 700; font-family: 'Monaco', 'Menlo', monospace;
        color: var(--primary-dark); background: rgba(96, 165, 250, 0.15);
        padding: 0.75rem 1.5rem; border-radius: 12px; letter-spacing: 0.05em;
      }
      .faces-grid {
        display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 1rem; margin-top: 1.5rem;
      }
      .face-card {
        padding: 1rem; background: white; border-radius: 12px; border: 1px solid var(--border);
        display: flex; align-items: center; gap: 0.75rem; transition: all 0.3s ease;
      }
      .face-card:hover { transform: translateY(-2px); box-shadow: var(--shadow); }
      .swatch-small {
        width: 40px; height: 40px; border-radius: 10px; border: 2px solid white;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
      }
      .face-info { flex: 1; }
      .face-hex {
        font-family: 'Monaco', 'Menlo', monospace; font-weight: 600; color: var(--text-primary);
        font-size: 0.875rem;
      }
      .face-meta { font-size: 0.75rem; color: var(--text-secondary); margin-top: 0.25rem; }
      .products-section { margin-top: 2rem; padding-top: 2rem; border-top: 2px solid var(--border); }
      .products-title {
        font-size: 1.5rem; font-weight: 700; margin-bottom: 1.5rem; color: var(--text-primary);
        display: flex; align-items: center; gap: 0.5rem;
      }
      .products-title::before { content: '✨'; font-size: 1.75rem; }
      .product-card {
        background: white; border-radius: 16px; padding: 1.5rem; margin-bottom: 1.5rem;
        border: 1px solid var(--border); box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
        transition: all 0.3s ease; position: relative; overflow: hidden;
      }
      .product-card::before {
        content: ''; position: absolute; top: 0; left: 0; width: 4px; height: 100%;
        background: linear-gradient(180deg, var(--primary) 0%, var(--secondary) 100%);
      }
      .product-card:hover { transform: translateY(-4px); box-shadow: var(--shadow-lg); }
      .product-badge {
        display: inline-block; padding: 0.375rem 0.75rem;
        background: linear-gradient(135deg, var(--primary) 0%, var(--primary-dark) 100%);
        color: white; border-radius: 8px; font-size: 0.75rem; font-weight: 700;
        text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 1rem;
      }
      .product-card.highlighted {
        background: linear-gradient(135deg, #e0f2fe 0%, #bae6fd 100%); border-color: #7dd3fc;
      }
      .product-card.highlighted::before {
        background: linear-gradient(180deg, #60a5fa 0%, #7dd3fc 100%); width: 6px;
      }
      .product-card.highlighted .product-badge {
        background: linear-gradient(135deg, #60a5fa 0%, #38bdf8 100%);
      }
      .product-name {
        font-size: 1.25rem; font-weight: 700; margin-bottom: 0.75rem; color: var(--text-primary);
        line-height: 1.4;
      }
      .product-detail {
        display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.5rem;
        color: var(--text-secondary); font-size: 0.9375rem;
      }
      .product-detail strong { color: var(--text-primary); font-weight: 600; }
      .product-link {
        display: inline-flex; align-items: center; gap: 0.5rem; margin-top: 1rem;
        padding: 0.75rem 1.5rem;
        background: linear-gradient(135deg, var(--primary) 0%, var(--primary-dark) 100%);
        color: white; text-decoration: none; border-radius: 10px; font-weight: 600;
        transition: all 0.3s ease; box-shadow: 0 4px 6px -1px rgba(59, 130, 246, 0.4);
      }
      .product-link:hover {
        transform: translateY(-2px); box-shadow: 0 10px 15px -3px rgba(59, 130, 246, 0.5);
      }
      .product-link::after {
        content: '→'; font-size: 1.25rem; transition: transform 0.3s ease;
      }
      .product-link:hover::after { transform: translateX(4px); }
      .muted { color: var(--text-secondary); }
      code { font-family: 'Monaco', 'Menlo', monospace; }
      @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
      @keyframes fadeInUp {
        from { opacity: 0; transform: translateY(20px); }
        to { opacity: 1; transform: translateY(0); }
      }
      @keyframes fadeInDown {
        from { opacity: 0; transform: translateY(-20px); }
        to { opacity: 1; transform: translateY(0); }
      }
      @keyframes shake {
        0%, 100% { transform: translateX(0); }
        25% { transform: translateX(-10px); }
        75% { transform: translateX(10px); }
      }
      @media (max-width: 640px) {
        .header h1 { font-size: 2rem; }
        .card { padding: 1.5rem; }
        .swatch-large { width: 80px; height: 80px; }
        .hex-code { font-size: 1.25rem; padding: 0.5rem 1rem; }
      }
    </style>
  </head>
  <body>
    <div class="container">
      <div class="header">
        <h1>Skin Tone Analyzer</h1>
        <p>Discover your perfect concealer match with AI-powered color science</p>
      </div>
      <div class="card">
        <div class="upload-section">
          <form method="post" action="/analyze" enctype="multipart/form-data" id="uploadForm">
            <label class="upload-label">
              <input type="file" name="image" accept="image/*" required id="fileInput">
              <div class="upload-text">Upload Your Photo</div>
              <div class="upload-hint">Click or drag an image here • JPG, PNG, WEBP supported</div>
            </label>
            <button type="submit" id="submitBtn">Analyze Skin Tone</button>
          </form>
        </div>
        {% if error %}
        <div class="error-box">
          <strong>⚠️ Error:</strong> {{ error }}
        </div>
        {% endif %}
        {% if results %}
        <div class="result-section">
          <div class="skin-tone-display">
            <div class="skin-tone-title">Detected Skin Tone</div>
            <div class="swatch-container">
              <div class="swatch-large" style="background: {{ results.primary_hex }}"></div>
              <div class="hex-code">{{ results.primary_hex }}</div>
            </div>
            {% if results.all_faces %}
            <div style="margin-top: 1.5rem;">
              <div class="muted" style="margin-bottom: 0.75rem; font-size: 0.875rem; font-weight: 600;">All Detected Faces</div>
              <div class="faces-grid">
                {% for face in results.all_faces %}
                <div class="face-card">
                  <div class="swatch-small" style="background: {{ face.skin_tone }}"></div>
                  <div class="face-info">
                    <div class="face-hex">{{ face.skin_tone }}</div>
                    <div class="face-meta">Label: {{ face.tone_label }} • Accuracy: {{ face.accuracy }}%</div>
                  </div>
                </div>
                {% endfor %}
              </div>
            </div>
            {% endif %}
          </div>
          {% if results.product_match %}
          <div class="products-section">
            <div class="products-title">Recommended Products</div>
            <div class="product-card">
              <span class="product-badge">Match</span>
              <div class="product-name">{{ results.product_match.brandName }}<br>{{ results.product_match.productName }}</div>
              <div class="product-detail">
                <strong>Shade:</strong> {{ results.product_match.shadeName }}
              </div>
              <div class="product-detail">
                <strong>Price:</strong> {{ results.product_match.price }}
              </div>
              <a href="{{ results.product_match.url }}" target="_blank" class="product-link">View Product</a>
            </div>
            {% if results.product_match.lighterShade %}
            <div class="product-card highlighted">
              <span class="product-badge">⭐ Recommended for Concealer</span>
              <div class="product-name">{{ results.product_match.lighterShade.brandName }}<br>{{ results.product_match.lighterShade.productName }}</div>
              <div class="product-detail">
                <strong>Shade:</strong> {{ results.product_match.lighterShade.shadeName }}
              </div>
              <div class="product-detail" style="margin-bottom: 0.25rem;">
                <strong>Price:</strong> {{ results.product_match.lighterShade.price }}
              </div>
              <div class="muted" style="font-size: 0.8125rem; margin-top: 0.5rem;">
                💡 One shade lighter is recommended for concealer application
              </div>
              <a href="{{ results.product_match.lighterShade.url }}" target="_blank" class="product-link">View Product</a>
            </div>
            {% endif %}
          </div>
          {% endif %}
        </div>
        {% endif %}
      </div>
    </div>
    <script>
      const form = document.getElementById('uploadForm');
      const fileInput = document.getElementById('fileInput');
      const submitBtn = document.getElementById('submitBtn');
      const uploadLabel = document.querySelector('.upload-label');
      fileInput.addEventListener('change', function(e) {
        if (e.target.files.length > 0) {
          const fileName = e.target.files[0].name;
          uploadLabel.querySelector('.upload-text').textContent = fileName;
          uploadLabel.querySelector('.upload-hint').textContent = 'Click to change file';
        }
      });
      form.addEventListener('submit', function() {
        submitBtn.textContent = 'Analyzing...';
        submitBtn.disabled = true;
      });
    </script>
  </body>
</html>"""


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


