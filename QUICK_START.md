# Quick Start: Deploy to Framer

## 🚀 Fastest Way to Get Started

### Step 1: Deploy Your API

Choose one of these quick deployment options:

#### Option A: Railway (Recommended - Easiest)
1. Go to [railway.app](https://railway.app)
2. Click "New Project" → "Deploy from GitHub repo"
3. Select this repository
4. Railway will auto-detect settings
5. Add environment variable: `PORT` (auto-set, but verify)
6. Your API URL will be: `https://your-app.railway.app/api/analyze_base64`

#### Option B: Render
1. Go to [render.com](https://render.com)
2. Create "New Web Service"
3. Connect GitHub repo
4. Settings:
   - **Build Command**: `pip install -r requirements-web.txt`
   - **Start Command**: `gunicorn src.webapp.wsgi:application`
   - **Environment**: Python 3
5. Deploy!

#### Option C: Heroku
```bash
heroku create your-app-name
git push heroku main
```

### Step 2: Add Component to Framer

1. **Open your Framer project**
2. **Add a Code Component**:
   - Click "+" → Components → Code Component
   - Name it "SkinToneAnalyzer"
3. **Copy the code**:
   - Open `framer-component.tsx` from this repo
   - Copy ALL the code
   - Paste into Framer's code editor
4. **Update the API URL**:
   - Find this line: `const API_URL = "https://your-api-domain.com/api/analyze_base64";`
   - Replace with your deployed API URL (from Step 1)
5. **Save and use**:
   - The component will appear in your Components panel
   - Drag it onto your canvas!

### Step 3: Test It

1. Upload a photo with a clear face
2. Wait for analysis (5-10 seconds)
3. See your skin tone and product recommendations!

## 📋 API Endpoints

Your deployed API has these endpoints:

- `POST /api/analyze_base64` - Main endpoint for Framer
  - Body: `{ "image": "data:image/jpeg;base64,..." }`
  - Returns: Full analysis with product matches

- `POST /api/analyze` - Alternative with file upload
  - Form data with `image` file

- `GET /` - Demo HTML page

## 🔧 Customization

### Change API URL in Framer Component

In `framer-component.tsx`, line 14:
```tsx
const API_URL = "https://your-actual-url.com/api/analyze_base64";
```

### Customize Styling

All styles are inline in the component. Modify colors, spacing, fonts to match your brand.

## 🐛 Troubleshooting

**"Failed to connect to server"**
- Check your API URL is correct
- Verify your server is deployed and running
- Check CORS settings (already enabled for `/api/*`)

**"No face detected"**
- Use a photo with good lighting
- Face should be clearly visible
- Try front-facing photos

**Component not showing**
- Make sure you saved the code in Framer
- Check browser console for errors
- Verify API URL is accessible

## 📞 Need Help?

1. Check `FRAMER_INTEGRATION.md` for detailed docs
2. Test your API directly: `curl -X POST https://your-api.com/api/analyze_base64 -H "Content-Type: application/json" -d '{"image":"data:image/png;base64,..."}'`
3. View API logs on your hosting platform

## ✅ Checklist

- [ ] API deployed and accessible
- [ ] API URL updated in Framer component
- [ ] Component added to Framer project
- [ ] Tested with a photo
- [ ] Customized styling (optional)

Done! 🎉

