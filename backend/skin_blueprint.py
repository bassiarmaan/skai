"""
Flask blueprint: POST /api/skin — multipart form 'image', returns JSON { hex, mean, pixels }.
Register with: app.register_blueprint(skin_blueprint, url_prefix="/api")
"""
import requests
from flask import Blueprint, jsonify, request

from skin_analysis import analyze_skin

skin_blueprint = Blueprint("skin", __name__, url_prefix="/api")


@skin_blueprint.route("/skin", methods=["POST"])
def post_skin():
    if not request.content_type or "multipart/form-data" not in request.content_type:
        return jsonify(error="Expected multipart/form-data with field 'image'"), 400

    if "image" not in request.files:
        return jsonify(error="Missing 'image' file"), 400

    file = request.files["image"]
    if not file or file.filename == "":
        return jsonify(error="Missing 'image' file"), 400

    try:
        image_bytes = file.read()
    except Exception as e:
        return jsonify(error="Failed to read image", details=str(e)), 400

    if not image_bytes:
        return jsonify(error="Empty image file"), 400

    try:
        include_debug = request.args.get("debug", "").lower() in ("1", "true", "yes")
        result = analyze_skin(image_bytes, include_debug=include_debug)
        return jsonify(result), 200
    except ValueError as e:
        msg = str(e)
        if "No skin pixels" in msg and "Try a clearer" in msg:
            return (
                jsonify(
                    error="No skin pixels detected in mask",
                    hint="Try a clearer face image (frontal face, good lighting)",
                ),
                422,
            )
        if "No skin pixels after trimming" in msg:
            return jsonify(error=msg), 422
        if "Missing REPLICATE_API_TOKEN" in msg:
            return jsonify(error="Missing REPLICATE_API_TOKEN on server"), 500
        if "Prediction timed out" in msg:
            return jsonify(error="Prediction timed out", hint="Try again with a smaller image"), 408
        if "Prediction failed" in msg or "canceled" in msg.lower():
            return jsonify(error=msg), 500
        if "Unexpected model output" in msg:
            return jsonify(error=msg), 502
        return jsonify(error=msg), 400
    except requests.RequestException as e:
        return (
            jsonify(error="Failed to download mask", details=str(e)),
            502,
        )
    except Exception as e:
        return (
            jsonify(error="Server error", details=str(e)),
            500,
        )
