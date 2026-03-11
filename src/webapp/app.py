from __future__ import annotations

import os
import json
import tempfile
import threading
from datetime import datetime
from typing import List, Dict, Any

from flask import Flask, request, jsonify, render_template_string, url_for
from flask_cors import CORS

# Ensure stone package is importable when running directly
import sys
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC_DIR = os.path.join(PROJECT_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from stone.api import process  # type: ignore
from webapp.product_matcher import find_product_match  # type: ignore


app = Flask(__name__, static_folder='static', static_url_path='/static')
CORS(app, resources={r"/api/*": {"origins": "*"}})
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10MB upload cap for safety

# Usage tracking
STATS_FILE = os.path.join(PROJECT_ROOT, "usage_stats.json")
_stats_lock = threading.Lock()


def load_stats() -> Dict[str, Any]:
    """Load usage statistics from file."""
    if os.path.exists(STATS_FILE):
        try:
            with open(STATS_FILE, 'r') as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "total_scans": 0,
        "successful_scans": 0,
        "failed_scans": 0,
        "first_scan": None,
        "last_scan": None,
    }


def save_stats(stats: Dict[str, Any]) -> None:
    """Save usage statistics to file."""
    try:
        with open(STATS_FILE, 'w') as f:
            json.dump(stats, f, indent=2)
    except Exception:
        pass  # Fail silently if we can't write stats


def increment_scan(success: bool = True) -> None:
    """Increment scan counter (thread-safe)."""
    with _stats_lock:
        stats = load_stats()
        stats["total_scans"] = stats.get("total_scans", 0) + 1
        if success:
            stats["successful_scans"] = stats.get("successful_scans", 0) + 1
        else:
            stats["failed_scans"] = stats.get("failed_scans", 0) + 1
        
        now = datetime.utcnow().isoformat()
        if not stats.get("first_scan"):
            stats["first_scan"] = now
        stats["last_scan"] = now
        
        save_stats(stats)


INDEX_HTML = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Skin Tone Analyzer | Find Your Perfect Match</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Afacad:wght@400;500;600;700&display=swap" rel="stylesheet">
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
        font-family: 'Afacad', sans-serif;
        min-height: 100vh; 
        background: #c2dcff;
        display: flex;
        align-items: flex-start;
        justify-content: center;
        padding: 2rem 1rem;
        padding-top: 2rem;
      }
      body.has-results {
        background: #c2dcff;
        padding: 2rem;
        align-items: flex-start;
        justify-content: center;
      }
      .container {
        transition: all 0.8s ease-out;
      }
      body.has-results .container {
        display: none !important;
        visibility: hidden;
      }
      body:not(.has-results) .container {
        position: relative;
        top: auto;
        left: auto;
        transform: translateX(0);
      }
      .results-layout {
        display: flex;
        gap: 4rem;
        max-width: 1400px;
        margin: 0 auto;
        width: 100%;
        opacity: 0;
        animation: fadeIn 0.5s ease-in-out 0.3s forwards;
        justify-content: center;
      }
      .results-left {
        flex: 0 0 500px;
        display: flex;
        flex-direction: column;
        gap: 1.5rem;
        align-items: flex-start;
        animation: slideInLeft 0.8s ease-out forwards;
      }
      @keyframes slideInLeft {
        from {
          transform: translateX(-100%);
          opacity: 0;
        }
        to {
          transform: translateX(0);
          opacity: 1;
        }
      }
      .analysis-title {
        font-family: 'Afacad', sans-serif;
        font-size: 3.5rem;
        font-weight: 600;
        color: #4a1c00;
        margin: 0;
        margin-top: 15px;
        margin-bottom: 0.75rem;
        text-align: center;
        text-transform: lowercase;
        line-height: 1;
        white-space: nowrap;
        width: 100%;
      }
      .image-display {
        background: #000;
        border-radius: 24px;
        width: 500px;
        height: 500px;
        overflow: hidden;
        display: flex;
        align-items: center;
        justify-content: center;
        align-self: center;
      }
      .image-display img {
        width: 100%;
        height: 100%;
        object-fit: cover;
      }
      .start-over-btn {
        padding: 0.8125rem 2rem;
        height: 50px;
        background: #D4F3FF;
        color: #4a1c00;
        border: none;
        border-radius: 22px;
        font-size: 1.25rem;
        font-weight: 500;
        cursor: pointer;
        transition: all 0.3s ease;
        width: 250px;
        text-align: center;
        font-family: 'Afacad', sans-serif;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
        display: inline-flex;
        align-items: center;
        justify-content: center;
        align-self: center;
      }
      .start-over-btn:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
      }
      .results-right {
        flex: 1;
        display: flex;
        flex-direction: row;
        gap: 4rem;
        animation: slideInRight 0.8s ease-out 0.5s both;
      }
      @keyframes slideInRight {
        from {
          transform: translateX(100%);
          opacity: 0;
        }
        to {
          transform: translateX(0);
          opacity: 1;
        }
      }
      .product-card-wrapper {
        flex: 1;
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
      }
      .product-title {
        font-size: 1.5rem;
        font-weight: 700;
        color: #4a1c00;
        font-family: 'Afacad', sans-serif;
        margin: 0;
        text-align: center;
      }
      .product-card-new {
        background: #bad3f5;
        border-radius: 16px;
        padding: 2rem;
        display: flex;
        flex-direction: column;
        gap: 1.5rem;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
        min-height: 400px;
        text-align: center;
      }
      .product-image-placeholder {
        width: 100%;
        aspect-ratio: 1;
        background: #bad3f5;
        border-radius: 12px;
        border: 2px solid rgba(74, 28, 0, 0.2);
        overflow: hidden;
        display: flex;
        align-items: center;
        justify-content: center;
      }
      .product-image-placeholder img {
        width: 100%;
        height: 100%;
        object-fit: cover;
        border-radius: 12px;
      }
      .product-info {
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
        color: #4a1c00;
        font-family: 'Afacad', sans-serif;
        align-items: center;
        text-align: center;
      }
      .product-name-new {
        font-size: 1.5rem;
        font-weight: 700;
        color: #4a1c00;
        margin-bottom: 0.5rem;
      }
      .product-brand,
      .product-shade,
      .product-price {
        font-size: 1.125rem;
        color: #4a1c00;
      }
      .product-url-link {
        color: #3b82f6;
        text-decoration: underline;
        font-size: 0.9375rem;
        margin-top: 0.5rem;
      }
      .product-url-link:hover {
        color: #2563eb;
      }
      .container { 
        width: 500px;
        height: 500px;
        display: flex;
        align-items: center;
        justify-content: center;
        position: relative;
        z-index: 1;
        background-size: cover;
        background-position: center;
        background-repeat: no-repeat;
        border-radius: 24px;
        overflow: hidden;
        transition: background-image 0.5s ease-in-out;
      }
      /* Background: use gradients so page works without static image files */
      .container.initial-state {
        background: linear-gradient(160deg, #a8d0f0 0%, #c2dcff 50%, #dbeafe 100%);
      }
      .container.file-selected {
        background: linear-gradient(160deg, #93c5fd 0%, #bfdbfe 100%);
      }
      /* Overlay to reduce opacity of selected background image */
      .background-overlay {
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(0, 0, 0, 0.5);
        z-index: 1;
        pointer-events: none;
        display: none;
        border-radius: 24px;
      }
      .container.file-selected .background-overlay {
        display: block;
      }
      /* White L-shaped corner decorations */
      .container::before {
        content: '';
        position: absolute;
        top: 20px;
        left: 20px;
        width: 40px;
        height: 40px;
        border: 3px solid #fff;
        border-right: none;
        border-bottom: none;
        border-radius: 8px 0 0 0;
        z-index: 2;
        pointer-events: none;
      }
      .container::after {
        content: '';
        position: absolute;
        bottom: 20px;
        right: 20px;
        width: 40px;
        height: 40px;
        border: 3px solid #fff;
        border-left: none;
        border-top: none;
        border-radius: 0 0 8px 0;
        z-index: 2;
        pointer-events: none;
      }
      .corner-top-right,
      .corner-bottom-left {
        position: absolute;
        width: 40px;
        height: 40px;
        border: 3px solid #fff;
        z-index: 2;
        pointer-events: none;
      }
      .corner-top-right {
        top: 20px;
        right: 20px;
        border-left: none;
        border-bottom: none;
        border-radius: 0 8px 0 0;
      }
      .corner-bottom-left {
        bottom: 20px;
        left: 20px;
        border-right: none;
        border-top: none;
        border-radius: 0 0 0 8px;
      }
      .upload-section { 
        text-align: center;
        width: 100%;
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 1rem;
        padding: 2rem;
        position: relative;
        z-index: 2;
        height: 100%;
        justify-content: center;
      }
      .upload-button-wrapper {
        position: relative;
        display: inline-block;
      }
      .upload-button {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 0.8125rem 3rem;
        height: 50px;
        background: #D4F3FF;
        color: #000;
        border: none;
        border-radius: 22px;
        font-size: 1.25rem;
        font-weight: 500;
        cursor: pointer;
        transition: all 0.3s ease;
        position: relative;
        width: 250px;
        text-align: center;
        font-family: 'Afacad', sans-serif;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
      }
      .upload-button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
      }
      .upload-button input[type="file"] {
        position: absolute;
        opacity: 0;
        width: 100%;
        height: 100%;
        cursor: pointer;
        top: 0;
        left: 0;
      }
      #actionButtons {
        display: none;
        flex-direction: row;
        gap: 1rem;
        align-items: center;
        justify-content: center;
        position: absolute;
        bottom: 30px;
        left: 0;
        right: 0;
        width: 100%;
        z-index: 10;
        pointer-events: auto;
      }
      #submitBtn {
        padding: 0.8125rem 2rem;
        height: 50px;
        background: linear-gradient(135deg, #a8d5e2 0%, #b8e0d2 100%);
        color: #000;
        border: none;
        border-radius: 22px;
        font-size: 1.25rem;
        font-weight: 500;
        cursor: pointer;
        transition: all 0.3s ease;
        width: 200px;
        text-align: center;
        font-family: 'Afacad', sans-serif;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
        display: inline-flex;
        align-items: center;
        justify-content: center;
      }
      #retakeBtn {
        padding: 0.8125rem 2rem;
        height: 50px;
        background: #69acc7;
        color: #000;
        border: none;
        border-radius: 22px;
        font-size: 1.25rem;
        font-weight: 500;
        cursor: pointer;
        transition: all 0.3s ease;
        width: 200px;
        text-align: center;
        font-family: 'Afacad', sans-serif;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
        display: inline-flex;
        align-items: center;
        justify-content: center;
      }
      #submitBtn:hover:not(:disabled),
      #retakeBtn:hover:not(:disabled) {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
      }
      #submitBtn:disabled {
        opacity: 0.7;
        cursor: not-allowed;
      }
      .card {
        background: var(--card-bg); backdrop-filter: blur(10px); border-radius: 24px;
        padding: 2.5rem; box-shadow: var(--shadow-lg); margin-bottom: 2rem;
        animation: fadeInUp 0.6s ease-out; border: 1px solid rgba(255, 255, 255, 0.2);
        width: 100%;
      }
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
        .results-layout {
          flex-direction: column;
          gap: 2rem;
          padding: 1rem;
        }
        .results-left {
          flex: 0 0 auto;
          width: 100%;
        }
        .image-display {
          width: 100%;
          max-width: 400px;
          height: 400px;
        }
        .analysis-title {
          font-size: 2.5rem;
        }
        .results-right {
          flex-direction: column;
          gap: 2rem;
          width: 100%;
        }
        .product-card-wrapper {
          width: 100%;
        }
      }
      .undertone-card {
        background: #bad3f5;
        border-radius: 16px;
        padding: 1.25rem 1.5rem;
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
        width: 100%;
        align-self: center;
        box-sizing: border-box;
      }
      .undertone-label {
        font-family: 'Afacad', sans-serif;
        font-size: 1rem;
        color: #4a1c00;
        opacity: 0.7;
        margin: 0;
      }
      .undertone-value {
        font-family: 'Afacad', sans-serif;
        font-size: 1.4rem;
        font-weight: 600;
        color: #4a1c00;
        margin: 0;
        text-transform: capitalize;
        display: flex;
        align-items: center;
        gap: 0.5rem;
      }
      .undertone-dot {
        width: 14px;
        height: 14px;
        border-radius: 50%;
        display: inline-block;
        flex-shrink: 0;
      }
      .undertone-dot.warm  { background: #e8a045; }
      .undertone-dot.cool  { background: #7ba7d4; }
      .undertone-dot.neutral { background: #9e8c7e; }
      .undertone-depth {
        font-family: 'Afacad', sans-serif;
        font-size: 0.95rem;
        color: #4a1c00;
        opacity: 0.75;
        margin: 0;
        text-transform: capitalize;
      }
    </style>
  </head>
  <body>
    <div class="container initial-state">
      <div class="background-overlay"></div>
      <div class="corner-top-right"></div>
      <div class="corner-bottom-left"></div>
        <div class="upload-section">
          <form method="post" action="/analyze" enctype="multipart/form-data" id="uploadForm">
          <div class="upload-button-wrapper">
            <button type="button" class="upload-button" id="uploadButton">
              <span id="buttonText">Upload Image</span>
              <input type="file" name="image" accept="image/*" required id="fileInput">
            </button>
          </div>
          </form>
        </div>
        <div id="actionButtons">
          <button type="submit" form="uploadForm" id="submitBtn">Analyze</button>
          <button type="button" id="retakeBtn">Reupload</button>
        </div>
        {% if error %}
        <div class="error-box">
          <strong>⚠️ Error:</strong> {{ error }}
        </div>
        {% endif %}
      </div>
    </div>
        {% if results %}
    <div class="results-layout">
      <div class="results-left">
        <h2 class="analysis-title">your skai analysis</h2>
        <div class="image-display">
          {% if results.uploaded_image %}
          <img src="{{ results.uploaded_image }}" alt="Uploaded image" />
          {% endif %}
        </div>
        <button class="start-over-btn" id="startOverBtn">Start Over</button>
        {% if results.undertone_analysis %}
        <div class="undertone-card">
          <p class="undertone-label">undertone</p>
          <p class="undertone-value">
            <span class="undertone-dot {{ results.undertone_analysis.undertone }}"></span>
            {{ results.undertone_analysis.undertone }}
          </p>
          <p class="undertone-label" style="margin-top:0.25rem;">skin depth</p>
          <p class="undertone-depth">{{ results.undertone_analysis.skin_depth | replace('_', ' ') }}</p>
        </div>
        {% endif %}
      </div>
      <div class="results-right">
          {% if results.product_match %}
        <div class="product-card-wrapper">
          <h3 class="product-title">PRODUCT 1</h3>
          <div class="product-card-new">
            <div class="product-image-placeholder">
              {% if results.product_match.image %}
              <img src="{{ results.product_match.image }}" alt="{{ results.product_match.productName }}" onerror="this.style.display='none'; this.parentElement.style.background='#bad3f5';" />
              {% endif %}
            </div>
            <div class="product-info">
              <div class="product-name-new">{{ results.product_match.productName }}</div>
              <div class="product-brand">Brand: {{ results.product_match.brandName }}</div>
              <div class="product-shade">Shade: {{ results.product_match.shadeName }}</div>
              <div class="product-price">Price: {{ results.product_match.price }}</div>
              <a href="{{ results.product_match.url }}" target="_blank" rel="noopener noreferrer" class="product-url-link">URL to buy it on the website</a>
              </div>
              </div>
            </div>
            {% if results.product_match.lighterShade %}
        <div class="product-card-wrapper">
          <h3 class="product-title">PRODUCT 2</h3>
          <div class="product-card-new">
            <div class="product-image-placeholder">
              {% if results.product_match.lighterShade.image %}
              <img src="{{ results.product_match.lighterShade.image }}" alt="{{ results.product_match.lighterShade.productName }}" onerror="this.style.display='none'; this.parentElement.style.background='#bad3f5';" />
              {% endif %}
              </div>
            <div class="product-info">
              <div class="product-name-new">{{ results.product_match.lighterShade.productName }}</div>
              <div class="product-brand">Brand: {{ results.product_match.lighterShade.brandName }}</div>
              <div class="product-shade">Shade: {{ results.product_match.lighterShade.shadeName }}</div>
              <div class="product-price">Price: {{ results.product_match.lighterShade.price }}</div>
              <a href="{{ results.product_match.lighterShade.url }}" target="_blank" rel="noopener noreferrer" class="product-url-link">URL to buy it on the website</a>
            </div>
          </div>
        </div>
        {% endif %}
        {% endif %}
      </div>
    </div>
    {% endif %}
    <script>
      {% if results %}
      document.body.classList.add('has-results');
      // Ensure container is hidden when page loads with results
      const containerOnLoad = document.querySelector('.container');
      if (containerOnLoad) {
        containerOnLoad.style.display = 'none';
        containerOnLoad.style.visibility = 'hidden';
      }
      {% endif %}
      const form = document.getElementById('uploadForm');
      const fileInput = document.getElementById('fileInput');
      const submitBtn = document.getElementById('submitBtn');
      const retakeBtn = document.getElementById('retakeBtn');
      const actionButtons = document.getElementById('actionButtons');
      const uploadButton = document.getElementById('uploadButton');
      const buttonText = document.getElementById('buttonText');
      const container = document.querySelector('.container');
      const startOverBtn = document.getElementById('startOverBtn');
      
      function resetToInitialState() {
        // Remove results
        const existingResults = document.querySelector('.results-layout');
        if (existingResults) {
          existingResults.remove();
        }
        
        // Remove has-results class
        document.body.classList.remove('has-results');
        
        // Reset container
        if (container) {
          container.classList.remove('file-selected');
          container.classList.add('initial-state');
          container.style.backgroundImage = '';
          container.style.position = 'relative';
          container.style.top = 'auto';
          container.style.left = 'auto';
          container.style.setProperty('display', 'block', 'important');
          container.style.setProperty('visibility', 'visible', 'important');
        }
        
        // Reset upload button
        if (uploadButton) {
          uploadButton.style.display = 'inline-block';
        }
        if (buttonText) {
          buttonText.textContent = 'Upload Image';
        }
        if (actionButtons) {
          actionButtons.style.display = 'none';
        }
        if (fileInput) {
          fileInput.value = '';
        }
        if (submitBtn) {
          submitBtn.disabled = false;
        }
        if (retakeBtn) {
          retakeBtn.disabled = false;
        }
      }
      
      if (startOverBtn) {
        startOverBtn.addEventListener('click', function() {
          resetToInitialState();
        });
      }
      
      fileInput.addEventListener('change', function(e) {
        if (e.target.files.length > 0) {
          const file = e.target.files[0];
          const reader = new FileReader();
          
          reader.onload = function(event) {
            // Set the uploaded image as the background
            container.classList.remove('initial-state');
            container.classList.add('file-selected');
            container.style.backgroundImage = `url(${event.target.result})`;
            
            // Hide upload button and show action buttons
            uploadButton.style.display = 'none';
            actionButtons.style.display = 'flex';
            submitBtn.textContent = 'Analyze';
            submitBtn.disabled = false;
          };
          
          reader.readAsDataURL(file);
        } else {
          resetToInitialState();
        }
      });
      
      retakeBtn.addEventListener('click', function() {
        resetToInitialState();
      });
      
      form.addEventListener('submit', function(e) {
        e.preventDefault();
        
        submitBtn.textContent = 'Analyzing...';
        submitBtn.disabled = true;
        retakeBtn.disabled = true;
        uploadButton.disabled = true;
        
        const formData = new FormData(form);
        
        fetch('/analyze', {
          method: 'POST',
          body: formData,
          headers: {
            'X-Requested-With': 'XMLHttpRequest'
          }
        })
        .then(response => response.text())
        .then(html => {
          // Create a temporary div to parse the HTML
          const tempDiv = document.createElement('div');
          tempDiv.innerHTML = html;
          
          // Remove any existing results
          const existingResults = document.querySelector('.results-layout');
          if (existingResults) {
            existingResults.remove();
          }
          
          // Extract the results section
          const resultsSection = tempDiv.querySelector('.results-layout');
          if (resultsSection) {
            // Add results to the page
            document.body.appendChild(resultsSection);
            
            // Hide container immediately
            if (container) {
              container.style.display = 'none';
              container.style.visibility = 'hidden';
            }
            
            // Add has-results class to hide container and show results
            document.body.classList.add('has-results');
            
            // Hide action buttons
            actionButtons.style.display = 'none';
            
            // Reattach event listener to the Start Over button
            const newStartOverBtn = document.getElementById('startOverBtn');
            if (newStartOverBtn) {
              newStartOverBtn.addEventListener('click', function() {
                resetToInitialState();
              });
            }
          } else {
            // Check for error message
            const errorDiv = tempDiv.querySelector('.error-message');
            if (errorDiv) {
              const errorContainer = document.querySelector('.error-container');
              if (errorContainer) {
                errorContainer.innerHTML = errorDiv.innerHTML;
                errorContainer.style.display = 'block';
              }
              submitBtn.textContent = 'Analyze';
              submitBtn.disabled = false;
              retakeBtn.disabled = false;
            }
          }
        })
        .catch(error => {
          console.error('Error:', error);
          submitBtn.textContent = 'Analyze';
          submitBtn.disabled = false;
          retakeBtn.disabled = false;
        });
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
        "undertone_analysis": primary.get("undertone_analysis"),
        "all_faces": [
            {
                "skin_tone": f.get("skin_tone"),
                "tone_label": f.get("tone_label"),
                "accuracy": f.get("accuracy"),
                "dominant_colors": [c.get("color") for c in f.get("dominant_colors", [])],
                "undertone_analysis": f.get("undertone_analysis"),
            }
            for f in faces
        ],
        "product_match": product_match,
    }


@app.get("/")
def index():
    # Generate static file URLs for background images
    initial_bg_url = url_for('static', filename='images/background-initial.jpg')
    selected_bg_url = url_for('static', filename='images/background-selected.jpg')
    return render_template_string(INDEX_HTML, 
                                 initial_bg_url=initial_bg_url,
                                 selected_bg_url=selected_bg_url)


@app.post("/analyze")
def analyze():
    # Generate static file URLs for background images
    initial_bg_url = url_for('static', filename='images/background-initial.jpg')
    selected_bg_url = url_for('static', filename='images/background-selected.jpg')
    
    if "image" not in request.files:
        return render_template_string(INDEX_HTML, 
                                     error="No file uploaded",
                                     initial_bg_url=initial_bg_url,
                                     selected_bg_url=selected_bg_url), 400
    file = request.files["image"]
    if file.filename == "":
        return render_template_string(INDEX_HTML, 
                                     error="Empty filename",
                                     initial_bg_url=initial_bg_url,
                                     selected_bg_url=selected_bg_url), 400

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
            return render_template_string(INDEX_HTML, 
                                         error=result["message"],
                                         initial_bg_url=initial_bg_url,
                                         selected_bg_url=selected_bg_url)  # invalid image

        extracted = extract_results(result)
        if not extracted["primary_hex"]:
            increment_scan(success=False)
            return render_template_string(INDEX_HTML, 
                                         error="No face detected. Try another photo.",
                                         initial_bg_url=initial_bg_url,
                                         selected_bg_url=selected_bg_url)

        # Track successful scan
        increment_scan(success=True)

        # Encode the uploaded image as base64 for display
        import base64
        with open(tmp_path, 'rb') as img_file:
            img_data = base64.b64encode(img_file.read()).decode('utf-8')
            img_ext = suffix.lstrip('.')
            img_mime = f"image/{img_ext}" if img_ext in ['jpg', 'jpeg', 'png', 'gif', 'webp'] else "image/jpeg"
            extracted['uploaded_image'] = f"data:{img_mime};base64,{img_data}"

        return render_template_string(INDEX_HTML, 
                                     results=extracted,
                                     initial_bg_url=initial_bg_url,
                                     selected_bg_url=selected_bg_url)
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
            increment_scan(success=False)
            return jsonify({"error": result["message"]}), 400
        extracted = extract_results(result)
        # Track scan
        if extracted.get("primary_hex"):
            increment_scan(success=True)
        else:
            increment_scan(success=False)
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
                increment_scan(success=False)
                return jsonify({"error": result["message"]}), 400
            extracted = extract_results(result)
            # Track scan
            if extracted.get("primary_hex"):
                increment_scan(success=True)
            else:
                increment_scan(success=False)
            return jsonify(extracted)
        finally:
            try:
                os.remove(tmp_path)
            except Exception:
                pass
    except Exception as e:
        increment_scan(success=False)
        return jsonify({"error": f"Invalid base64 image: {e}"}), 400


@app.get("/api/stats")
def get_stats():
    """Get usage statistics as JSON."""
    stats = load_stats()
    return jsonify(stats)


@app.get("/stats")
def stats_page():
    """Simple HTML page to view statistics."""
    stats = load_stats()
    success_rate = round((stats.get('successful_scans', 0) / max(stats.get('total_scans', 1), 1)) * 100, 1) if stats.get('total_scans', 0) > 0 else 0
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Usage Statistics</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                max-width: 800px;
                margin: 50px auto;
                padding: 20px;
                background: #f5f5f5;
            }}
            .stats-container {{
                background: white;
                padding: 30px;
                border-radius: 10px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }}
            h1 {{
                color: #333;
                border-bottom: 3px solid #4a90e2;
                padding-bottom: 10px;
            }}
            .stat-item {{
                margin: 20px 0;
                padding: 15px;
                background: #f9f9f9;
                border-left: 4px solid #4a90e2;
                border-radius: 5px;
            }}
            .stat-label {{
                font-weight: bold;
                color: #666;
                font-size: 14px;
                text-transform: uppercase;
            }}
            .stat-value {{
                font-size: 32px;
                color: #333;
                margin-top: 5px;
            }}
            .timestamp {{
                color: #999;
                font-size: 12px;
                margin-top: 5px;
            }}
        </style>
    </head>
    <body>
        <div class="stats-container">
            <h1>📊 Scanner Usage Statistics</h1>
            
            <div class="stat-item">
                <div class="stat-label">Total Scans</div>
                <div class="stat-value">{stats.get('total_scans', 0)}</div>
            </div>
            
            <div class="stat-item">
                <div class="stat-label">Successful Scans</div>
                <div class="stat-value">{stats.get('successful_scans', 0)}</div>
            </div>
            
            <div class="stat-item">
                <div class="stat-label">Failed Scans</div>
                <div class="stat-value">{stats.get('failed_scans', 0)}</div>
            </div>
            
            <div class="stat-item">
                <div class="stat-label">Success Rate</div>
                <div class="stat-value">{success_rate}%</div>
            </div>
            
            {f'<div class="stat-item"><div class="stat-label">First Scan</div><div class="stat-value" style="font-size: 16px;">{stats.get("first_scan", "N/A")}</div></div>' if stats.get('first_scan') else ''}
            {f'<div class="stat-item"><div class="stat-label">Last Scan</div><div class="stat-value" style="font-size: 16px;">{stats.get("last_scan", "N/A")}</div></div>' if stats.get('last_scan') else ''}
            
            <p style="margin-top: 30px; color: #999; font-size: 12px;">
                <a href="/">← Back to Scanner</a> | 
                <a href="/api/stats">View JSON API</a>
            </p>
        </div>
    </body>
    </html>
    """
    return html


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)


