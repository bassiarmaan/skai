# Add POST /api/skin to your Flask app (Render)

This folder contains a drop-in JSON API that matches the Next.js `/api/skin` contract so the mobile app can call `POST https://skai-vmn7.onrender.com/api/skin`.

## 1. Copy the Python files into your Flask app

Copy into the **same directory as your Flask app** (the one that has `wsgi.py` or where you create the `app` object), e.g. `src/webapp/`:

- `skin_analysis.py`
- `skin_blueprint.py`

So you have e.g.:

```
src/webapp/
  wsgi.py
  ...
  skin_analysis.py
  skin_blueprint.py
```

## 2. Add dependency

Add to your `requirements-web.txt` (or whatever file you use for pip):

```
replicate>=0.25.0
```

You already have `requests`, `Pillow`, and `numpy` from your current build; this adds only `replicate`.

## 3. Register the blueprint

Where you create your Flask app (e.g. in `wsgi.py` or `app.py`), after `app = Flask(...)`:

```python
from skin_blueprint import skin_blueprint
app.register_blueprint(skin_blueprint)
```

If your app lives in a package, use the package path, e.g.:

```python
from src.webapp.skin_blueprint import skin_blueprint
app.register_blueprint(skin_blueprint)
```

That registers **POST /api/skin** (multipart form field `image`, returns JSON `hex`, `mean`, `pixels`).

## 4. Environment variable on Render

In Render → your service → **Environment**, ensure:

- **REPLICATE_API_TOKEN** = your Replicate API token

Same as for the rest of your app.

## 5. Deploy

Push the new files and updated `requirements-web.txt`, then redeploy. Test:

```bash
curl -i -X POST -F "image=@/path/to/photo.jpg" https://skai-vmn7.onrender.com/api/skin
```

You should get **200** and JSON like `{"hex":"#c48f76","mean":{"r":196,"g":143,"b":118},"pixels":12345}`.
