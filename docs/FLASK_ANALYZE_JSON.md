# Make `/analyze` return JSON for the mobile app

The mobile app calls **`POST /analyze`** with **`Accept: application/json`**. Your Flask app should return JSON (same shape as below) when that header is present; otherwise keep returning HTML for the web form.

In your existing **`/analyze`** route, after you run the analysis and have the result (hex, mean RGB, pixel count), add something like:

```python
# If the client wants JSON (e.g. mobile app), return JSON instead of HTML
if request.accept_mimetypes.best_match(["application/json", "text/html"]) == "application/json":
    return jsonify({
        "hex": hex_value,           # e.g. "#c48f76"
        "mean": {"r": r, "g": g, "b": b},
        "pixels": pixel_count,
    }), 200

# Otherwise render the HTML results page as you do now
return render_template("results.html", ...)
```

On errors (no face, analysis failed, etc.), return JSON when they asked for JSON:

```python
if request.accept_mimetypes.best_match(["application/json", "text/html"]) == "application/json":
    return jsonify({"error": "No skin pixels detected", "hint": "Try a clearer face image (frontal face, good lighting)"}), 422
```

Then the mobile app can use **`POST https://skai-vmn7.onrender.com/analyze`** with **`Accept: application/json`** and parse the JSON response. No separate `/api/skin` route needed.
