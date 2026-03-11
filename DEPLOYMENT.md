# Deployment Guide for Render

This guide will help you deploy the Skin Tone Classifier to Render.

## Prerequisites

- GitHub account with this repository
- Render account (sign up at [render.com](https://render.com))

## Quick Deploy

### Option 1: Automatic (Recommended)

1. **Push to GitHub**: Make sure your code is pushed to a GitHub repository

2. **Create New Web Service on Render**:
   - Go to [Render Dashboard](https://dashboard.render.com)
   - Click "New +" → "Web Service"
   - Connect your GitHub account if not already connected
   - Select your repository

3. **Auto-Configuration**:
   - Render will automatically detect:
     - `render.yaml` (if present) - uses this for configuration
     - `Procfile` - uses this for start command
     - `requirements-web.txt` - uses this for dependencies
     - `runtime.txt` - uses this for Python version

4. **Deploy**: Click "Create Web Service" and Render will deploy automatically

### Option 2: Manual Configuration

If you prefer manual configuration:

1. **Create New Web Service**:
   - Name: `skin-tone-classifier` (or your preferred name)
   - Environment: `Python 3`
   - Region: Choose closest to your users

2. **Build Settings:
   - Build Command: `pip install -r requirements-web.txt`
   - Start Command: `gunicorn src.webapp.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120`

3. **Environment Variables** (optional):
   - `FLASK_ENV`: `production`
   - `FLASK_DEBUG`: `0`

4. **Deploy**: Click "Create Web Service"

## Post-Deployment

### Verify Deployment

1. **Check Health**: Visit `https://your-app.onrender.com/`
   - You should see the upload interface

2. **Test API**: 
   ```bash
   curl https://your-app.onrender.com/api/analyze_base64 \
     -H "Content-Type: application/json" \
     -d '{"image": "data:image/jpeg;base64,..."}'
   ```

### Important Notes

- **Free Tier**: Spins down after 15 minutes of inactivity
- **First Request**: May take 30-60 seconds (cold start)
- **File Size Limit**: 10MB per upload (configured in app.py)
- **Static Files**: Automatically served from `/static/` directory

## Troubleshooting

### Build Fails

- Check that `requirements-web.txt` is in the root directory
- Verify Python version in `runtime.txt` matches Render's supported versions
- Check build logs for specific error messages

### App Crashes on Start

- Verify `Procfile` exists and has correct format
- Check that `src/webapp/wsgi.py` exists
- Review application logs in Render dashboard

### Static Files Not Loading

- Verify `src/webapp/static/` directory exists
- Check that static files are committed to git
- Ensure Flask static folder configuration is correct

### Product Matching Not Working

- Verify `concealer_products_hex copy.json` is in the root directory
- Check that the file is committed to git (not in .gitignore)
- Review application logs for file path errors

## Environment Variables

Optional environment variables you can set in Render:

- `FLASK_ENV`: Set to `production` for production mode
- `FLASK_DEBUG`: Set to `0` to disable debug mode
- `PORT`: Automatically set by Render (don't override)

## Scaling

For production use with higher traffic:

1. **Upgrade to paid plan** for better performance
2. **Increase workers** in Procfile: `--workers 4` (adjust based on your plan)
3. **Monitor** application logs and metrics in Render dashboard

## Support

If you encounter issues:

1. Check Render application logs
2. Review build logs for dependency issues
3. Verify all files are committed to git
4. Ensure Python version compatibility

