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
# Clone the repository
git clone https://github.com/your-username/SkinToneClassifier.git
cd SkinToneClassifier

# Install dependencies
pip install -r requirements-web.txt

# Run the server
python src/webapp/app.py
```

Visit `http://localhost:8000` to see the demo interface.

## 📋 API Endpoints

### POST `/api/analyze_base64`

Analyze a skin tone from a base64-encoded image.

**Request:**
```json
{
  "image": "data:image/jpeg;base64,/9j/4AAQSkZJRg..."
}
```

**Response:**
```json
{
  "primary_hex": "#E4C090",
  "all_faces": [
    {
      "skin_tone": "#E4C090",
      "tone_label": "CY",
      "accuracy": 95.2,
      "dominant_colors": ["#E4C090", "#D8A680"]
    }
  ],
  "product_match": {
    "productName": "Vanish™ Airbrush Concealer",
    "brandName": "Hourglass",
    "price": "$20.00 - $38.00",
    "url": "https://www.sephora.com/product/...?skuId=2302909",
    "shadeName": "Birch 1 Fair, Neutral Undertones",
    "skuId": "2302909",
    "matchedHex": "#e4c090",
    "distance": 2.5,
    "lighterShade": {
      "productName": "Vanish™ Airbrush Concealer",
      "brandName": "Hourglass",
      "price": "$20.00 - $38.00",
      "url": "https://www.sephora.com/product/...?skuId=2857134",
      "shadeName": "Stone 1.3 very fair, cool",
      "skuId": "2857134",
      "matchedHex": "#f0e0e0",
      "distance": 5.2
    }
  }
}
```

### POST `/api/analyze`

Analyze a skin tone from a multipart file upload.

**Request:**
- Method: `POST`
- Content-Type: `multipart/form-data`
- Body: `image` (file)

**Query Parameters:**
- `palette`: `perla` | `yadon-ostfeld` | `proder` | `monk` (default: `yadon-ostfeld`)
- `t`: threshold (default: `0.15`)
- `scale`: scale factor (default: `1.1`)
- `nbrs`: min neighbors (default: `5`)
- `minw`, `minh`: minimum face size (default: `90`)
- `w`: image width (default: `250`)
- `n_colors`: number of dominant colors (default: `2`)

### POST `/analyze`

HTML form endpoint for browser-based testing. Returns an HTML page with results.

### GET `/`

Demo HTML interface for testing the API.

## 🎨 Framer Integration

This project includes a ready-to-use React component for Framer websites.

### Quick Setup

1. **Get Your API URL**
   - Deploy to Render (see [Deployment](#deployment))
   - Copy your API endpoint: `https://your-app.onrender.com/api/analyze_base64`

2. **Add Component to Framer**
   - In Framer, create a new Code Component
   - Copy the code from `framer-component.tsx`
   - Update the `API_URL` constant with your endpoint
   - Save and use!

3. **Customize**
   - All styling is inline - modify colors, fonts, and layout to match your brand

For detailed integration instructions, see the component file or refer to the deployment guide.

## 🏗️ Architecture

### Project Structure

```
SkinToneClassifier/
├── src/
│   ├── stone/              # Core library (from original project)
│   │   ├── api.py          # Main processing function
│   │   └── image.py        # Image processing & classification
│   └── webapp/             # Web API
│       ├── app.py          # Flask application
│       ├── product_matcher.py  # Product matching logic
│       └── wsgi.py         # WSGI entry point
├── concealer_products_hex copy.json  # Product database
├── requirements-web.txt    # Web dependencies
├── Procfile               # Deployment config
├── runtime.txt           # Python version
└── framer-component.tsx   # Framer React component
```

### How It Works

1. **Image Upload**: User uploads an image via API or web interface
2. **Face Detection**: OpenCV detects faces in the image
3. **Skin Analysis**: Dominant colors are extracted using k-means clustering
4. **Tone Classification**: Colors are matched to the selected palette using CIE2000 color distance
5. **Product Matching**: The detected hex code is matched to concealer shades in the product database
6. **Recommendations**: Returns both exact match and lighter shade recommendations

## 🛍️ Product Matching

The product matcher uses advanced color science to find the perfect concealer match:

- **CIE2000 Color Distance**: Uses perceptually uniform color distance (same algorithm as skin tone classification)
- **Exact SKU Matching**: Each recommendation includes the exact product URL with the correct SKU parameter
- **Dual Recommendations**: 
  - **Match**: Closest matching shade to the detected skin tone
  - **1 Shade Lighter**: Recommended lighter shade for concealer application (typically 1 shade lighter works best for concealer)

The product database includes:
- Product names and brands
- Individual shade names and hex codes
- Prices
- Direct purchase URLs with SKU-specific links

## 🚀 Deployment

### Render (Recommended)

1. **Create Account**: Sign up at [render.com](https://render.com)

2. **Connect Repository**: 
   - Click "New +" → "Web Service"
   - Connect your GitHub repository

3. **Configure Service**:
   - **Name**: Your service name
   - **Environment**: Python 3
   - **Build Command**: `pip install -r requirements-web.txt`
   - **Start Command**: (Render will automatically use the `Procfile` if present, or use: `gunicorn src.webapp.wsgi:application`)
   
   **Note**: This project includes a `Procfile` and `render.yaml` for automatic configuration. Render will detect and use these automatically.

4. **Deploy**: Render will automatically deploy on every push to main

5. **Get URL**: Your API will be available at `https://your-app.onrender.com`

**Note**: The free tier spins down after 15 minutes of inactivity. First request may take 30-60 seconds.

### Other Platforms

#### Heroku

```bash
heroku create your-app-name
git push heroku main
```

#### Railway

1. Connect GitHub repo
2. Render auto-detects Python projects
3. Add environment variable: `PORT` (auto-set)

#### Docker

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements-web.txt .
RUN pip install -r requirements-web.txt
COPY . .
CMD ["gunicorn", "src.webapp.wsgi:application", "--bind", "0.0.0.0:$PORT"]
```

## 📦 Requirements

### Web API Dependencies

- `opencv-python-headless` - Image processing (headless version)
- `numpy` - Numerical operations
- `colormath` - Color science and distance calculations
- `Flask` - Web framework
- `Flask-CORS` - Cross-origin resource sharing
- `gunicorn` - Production WSGI server
- `Pillow` - Image handling

See `requirements-web.txt` for exact versions.

## 🔧 Configuration

### Environment Variables

Optional environment variables:

- `FLASK_ENV`: Set to `production` for production mode
- `FLASK_DEBUG`: Set to `0` to disable debug mode
- `PORT`: Automatically set by hosting platform (don't override)

### API Parameters

Customize detection sensitivity via query parameters:

- `threshold`: Skin area threshold (default: `0.15`)
- `scale`: Detection scale factor (default: `1.1`)
- `min_nbrs`: Minimum neighbors for face detection (default: `5`)
- `min_size`: Minimum face size in pixels (default: `90x90`)

## 🧪 Testing

### Test the API

```bash
# Using curl
curl -X POST http://localhost:8000/api/analyze_base64 \
  -H "Content-Type: application/json" \
  -d '{"image": "data:image/png;base64,YOUR_BASE64_STRING"}'

# Using Python
import requests
import base64

with open("test_image.jpg", "rb") as f:
    img_data = base64.b64encode(f.read()).decode()
    
response = requests.post(
    "http://localhost:8000/api/analyze_base64",
    json={"image": f"data:image/jpeg;base64,{img_data}"}
)
print(response.json())
```

### Test Locally

```bash
# Start server
python src/webapp/app.py

# Visit demo page
open http://localhost:8000
```

## 🔬 Color Science

This project uses scientific color palettes and advanced color matching:

- **PERLA Palette**: 11-color scale for general skin tone classification
- **Yadon-Ostfeld Palette**: 10-color scale based on academic research
- **PRODER Palette**: 11-color scale for Latin American skin tones
- **CIE2000 Distance**: Perceptually uniform color distance calculation (accounts for human color perception)

The product matching uses the same CIE2000 algorithm to ensure recommendations are visually accurate.

## 📊 Product Database

The product database (`concealer_products_hex copy.json`) contains:

- **16,000+ concealer shades** from major brands
- **Product information**: Brand, name, price, URLs
- **Shade data**: Names, hex codes, SKU IDs
- **Direct links**: SKU-specific URLs for each shade

The database is automatically loaded and indexed for fast matching.

## 🤝 Contributing

Contributions are welcome! Areas for improvement:

- Additional product databases
- More color palettes
- Performance optimizations
- Additional API endpoints
- UI improvements

## 📄 License

This project extends the [Skin Tone Classifier](https://github.com/ChenglongMa/SkinToneClassifier) library, which is licensed under its original license.

## 🙏 Acknowledgments

- **Base Library**: Built on [Skin Tone Classifier](https://github.com/ChenglongMa/SkinToneClassifier) by Chenglong Ma
- **Color Science**: Uses CIE2000 color distance algorithm
- **Face Detection**: OpenCV Haar Cascades
- **Product Data**: Sephora concealer product database

## 🔗 Links

- **Original Library**: [Skin Tone Classifier](https://github.com/ChenglongMa/SkinToneClassifier)
- **Documentation**: See original library README for detailed usage
- **Issues**: Open an issue for bugs or feature requests

## 📧 Support

For questions or issues:
1. Check the [original library documentation](https://github.com/ChenglongMa/SkinToneClassifier)
2. Review the API examples above
3. Open an issue with your question

---

**Made with ❤️ for inclusive beauty technology**
