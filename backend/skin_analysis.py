"""
Skin tone extraction using Replicate bisenet-faces mask + YCbCr heuristic.
Returns same JSON contract as Next.js /api/skin: hex, mean, pixels.
"""
import io
import os
import tempfile
from typing import Any

import numpy as np
import replicate
import requests
from PIL import Image


REPLICATE_VERSION = "fermatresearch/bisenet-faces:656c2a0d1673fc1f7413046ad20c547958889cd2983ce9c14687e8f2a9946778"


def _to_ycbcr(r: int, g: int, b: int) -> tuple[float, float, float]:
    y = 0.299 * r + 0.587 * g + 0.114 * b
    cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b
    cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b
    return (y, cb, cr)


def _is_skin_pixel(r: int, g: int, b: int) -> bool:
    y, cb, cr = _to_ycbcr(r, g, b)
    y_ok = 70 <= y <= 245
    cb_ok = 77 <= cb <= 127
    cr_ok = 133 <= cr <= 173
    warm_rgb = r > g and g > b and (r - b) >= 12
    return y_ok and cb_ok and cr_ok and warm_rgb


def _get_mask_url(image_bytes: bytes) -> str:
    token = os.environ.get("REPLICATE_API_TOKEN")
    if not token:
        raise ValueError("Missing REPLICATE_API_TOKEN on server")
    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
        f.write(image_bytes)
        path = f.name
    try:
        with open(path, "rb") as f:
            output = replicate.run(
                REPLICATE_VERSION,
                input={"image": f},
            )
    except Exception as e:
        err_msg = str(e).lower()
        if "timeout" in err_msg or "timed out" in err_msg:
            raise ValueError("Prediction timed out. Try again with a smaller image.") from e
        if "canceled" in err_msg:
            raise ValueError("Prediction was canceled") from e
        raise ValueError(f"Prediction failed: {e}") from e
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass
    if output is None:
        raise ValueError("Prediction failed")
    first = output[0] if isinstance(output, list) else output
    if hasattr(first, "url"):
        return first.url
    if isinstance(first, str) and first.startswith("http"):
        return first
    raise ValueError("Unexpected model output format")


def _fetch_mask_buffer(mask_url: str) -> bytes:
    r = requests.get(mask_url, timeout=30)
    r.raise_for_status()
    return r.content


def analyze_skin(image_bytes: bytes, include_debug: bool = False) -> dict[str, Any]:
    """
    Run Replicate face parsing, detect skin classes with YCbCr, compute trimmed mean RGB, return hex.
    Raises ValueError with message (and optional hint) for client error responses.
    """
    mask_url = _get_mask_url(image_bytes)
    mask_bytes = _fetch_mask_buffer(mask_url)

    mask_pil = Image.open(io.BytesIO(mask_bytes)).convert("L")
    mask_arr = np.array(mask_pil)
    mask_h, mask_w = mask_arr.shape

    orig = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    orig = orig.resize((mask_w, mask_h), Image.Resampling.NEAREST)
    img_rgb = np.array(orig)
    h, w = mask_arr.shape
    mask_flat = mask_arr.ravel()
    img_flat = img_rgb.reshape(-1, 3)

    class_counts: dict[int, int] = {}
    for v in mask_flat:
        class_counts[int(v)] = class_counts.get(int(v), 0) + 1

    candidates = sorted(
        [{"class_id": k, "pixels": v} for k, v in class_counts.items() if v >= 500],
        key=lambda x: -x["pixels"],
    )[:30]

    candidate_scores: dict[int, dict[str, float]] = {
        c["class_id"]: {"pixels": 0, "skin_like": 0, "sum_y": 0, "sum_y_skin": 0}
        for c in candidates
    }

    for p in range(len(mask_flat)):
        cid = int(mask_flat[p])
        if cid not in candidate_scores:
            continue
        r, g, b = int(img_flat[p, 0]), int(img_flat[p, 1]), int(img_flat[p, 2])
        y, _, _ = _to_ycbcr(r, g, b)
        candidate_scores[cid]["pixels"] += 1
        candidate_scores[cid]["sum_y"] += y
        if _is_skin_pixel(r, g, b):
            candidate_scores[cid]["skin_like"] += 1
            candidate_scores[cid]["sum_y_skin"] += y

    selected_classes: list[int] = []
    for c in candidates:
        cid = c["class_id"]
        s = candidate_scores[cid]
        if s["pixels"] == 0:
            continue
        ratio = s["skin_like"] / s["pixels"]
        avg_y_skin = (s["sum_y_skin"] / s["skin_like"]) if s["skin_like"] > 0 else 0
        if ratio >= 0.4 and s["pixels"] >= 1500 and avg_y_skin >= 95:
            selected_classes.append(cid)

    if not selected_classes and candidates:
        best_ratio = -1.0
        best_id = candidates[0]["class_id"]
        for c in candidates:
            s = candidate_scores.get(c["class_id"])
            if s and s["pixels"] > 0:
                ratio = s["skin_like"] / s["pixels"]
                if ratio > best_ratio:
                    best_ratio = ratio
                    best_id = c["class_id"]
        selected_classes = [best_id]

    skin_rgb: list[tuple[int, int, int]] = []
    for p in range(len(mask_flat)):
        if int(mask_flat[p]) not in selected_classes:
            continue
        r, g, b = int(img_flat[p, 0]), int(img_flat[p, 1]), int(img_flat[p, 2])
        if _is_skin_pixel(r, g, b):
            skin_rgb.append((r, g, b))

    if not skin_rgb:
        raise ValueError(
            "No skin pixels detected in mask. Try a clearer face image (frontal face, good lighting)."
        )

    r_vals = [x[0] for x in skin_rgb]
    g_vals = [x[1] for x in skin_rgb]
    b_vals = [x[2] for x in skin_rgb]
    trim_pct = 0.1
    n = len(r_vals)
    trim_n = max(0, int(n * trim_pct))
    if n <= 2 * trim_n:
        trim_n = 0
    r_trim = sorted(r_vals)[trim_n : n - trim_n] if trim_n else r_vals
    g_trim = sorted(g_vals)[trim_n : n - trim_n] if trim_n else g_vals
    b_trim = sorted(b_vals)[trim_n : n - trim_n] if trim_n else b_vals
    if not r_trim:
        raise ValueError("No skin pixels after trimming")
    mean_r = round(sum(r_trim) / len(r_trim))
    mean_g = round(sum(g_trim) / len(g_trim))
    mean_b = round(sum(b_trim) / len(b_trim))
    hex_color = f"#{mean_r:02x}{mean_g:02x}{mean_b:02x}"

    out: dict[str, Any] = {
        "hex": hex_color,
        "mean": {"r": mean_r, "g": mean_g, "b": mean_b},
        "pixels": len(r_trim),
        "method": "trimmed_mean_auto_skin",
    }
    if include_debug:
        out["debug"] = {
            "usedSkinClasses": selected_classes,
            "totalSkinPixels": len(skin_rgb),
        }
    return out
