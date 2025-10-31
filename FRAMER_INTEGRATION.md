# Framer Integration Guide

This guide shows you how to integrate the Skin Tone Classifier API into your Framer website.

## Prerequisites

1. Deploy your API server (see Deployment section below)
2. Get your API endpoint URL (e.g., `https://your-api.com/api/analyze_base64`)

## Option 1: Using Framer's Custom Code Component (Recommended)

### Step 1: Add Custom Code Component

1. In Framer, drag a **Code Component** from the Components panel
2. Paste the following code:

```tsx
import React, { useState } from "react";
import { addPropertyControls, ControlType } from "framer";

// Replace with your API endpoint URL
const API_URL = "https://your-api-domain.com/api/analyze_base64";

interface ProductMatch {
  productName: string;
  brandName: string;
  price: string;
  url: string;
  shadeName: string;
  skuId: string;
  matchedHex: string;
  distance: number;
  lighterShade?: ProductMatch;
}

interface AnalysisResult {
  primary_hex: string | null;
  all_faces: Array<{
    skin_tone: string;
    tone_label: string;
    accuracy: number;
    dominant_colors: string[];
  }>;
  product_match: ProductMatch | null;
  error?: string;
}

export function SkinToneAnalyzer() {
  const [image, setImage] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleImageUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Validate file type
    if (!file.type.startsWith("image/")) {
      setError("Please upload an image file");
      return;
    }

    // Convert to base64
    const reader = new FileReader();
    reader.onloadend = async () => {
      const base64String = reader.result as string;
      setImage(base64String);
      await analyzeImage(base64String);
    };
    reader.readAsDataURL(file);
  };

  const analyzeImage = async (base64String: string) => {
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const response = await fetch(API_URL, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ image: base64String }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || "Failed to analyze image");
      }

      const data: AnalysisResult = await response.json();
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "An error occurred");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ padding: "24px", maxWidth: "600px", margin: "0 auto" }}>
      <h2 style={{ marginBottom: "16px" }}>Find Your Perfect Concealer</h2>
      
      {/* Upload Section */}
      <div style={{ marginBottom: "24px" }}>
        <input
          type="file"
          accept="image/*"
          onChange={handleImageUpload}
          disabled={loading}
          style={{
            padding: "12px",
            border: "2px dashed #ccc",
            borderRadius: "8px",
            width: "100%",
            cursor: loading ? "not-allowed" : "pointer",
          }}
        />
      </div>

      {/* Loading State */}
      {loading && (
        <div style={{ textAlign: "center", padding: "24px" }}>
          <p>Analyzing your skin tone...</p>
        </div>
      )}

      {/* Error State */}
      {error && (
        <div
          style={{
            padding: "12px",
            backgroundColor: "#fee",
            border: "1px solid #fcc",
            borderRadius: "8px",
            color: "#c00",
            marginBottom: "16px",
          }}
        >
          {error}
        </div>
      )}

      {/* Results */}
      {result && result.primary_hex && (
        <div style={{ marginTop: "24px" }}>
          {/* Skin Tone Display */}
          <div
            style={{
              padding: "16px",
              backgroundColor: "#f8fafc",
              borderRadius: "8px",
              marginBottom: "24px",
            }}
          >
            <h3 style={{ marginTop: 0, marginBottom: "12px" }}>
              Detected Skin Tone
            </h3>
            <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
              <div
                style={{
                  width: "64px",
                  height: "64px",
                  borderRadius: "8px",
                  backgroundColor: result.primary_hex,
                  border: "1px solid #ddd",
                }}
              />
              <code style={{ fontSize: "18px", fontWeight: "bold" }}>
                {result.primary_hex}
              </code>
            </div>
          </div>

          {/* Product Recommendations */}
          {result.product_match && (
            <div>
              <h3 style={{ marginBottom: "16px" }}>Recommended Products</h3>

              {/* Matched Shade */}
              <div
                style={{
                  padding: "16px",
                  backgroundColor: "#fff",
                  border: "1px solid #e5e7eb",
                  borderRadius: "8px",
                  marginBottom: "16px",
                }}
              >
                <div
                  style={{
                    fontSize: "12px",
                    fontWeight: "600",
                    color: "#6b7280",
                    textTransform: "uppercase",
                    marginBottom: "8px",
                  }}
                >
                  Match
                </div>
                <div style={{ marginBottom: "4px" }}>
                  <strong>
                    {result.product_match.brandName} -{" "}
                    {result.product_match.productName}
                  </strong>
                </div>
                <div style={{ color: "#6b7280", marginBottom: "4px" }}>
                  Shade: {result.product_match.shadeName}
                </div>
                <div style={{ color: "#6b7280", marginBottom: "12px" }}>
                  Price: {result.product_match.price}
                </div>
                <a
                  href={result.product_match.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  style={{
                    color: "#2563eb",
                    textDecoration: "none",
                    fontWeight: "500",
                  }}
                >
                  View Product →
                </a>
              </div>

              {/* Lighter Shade */}
              {result.product_match.lighterShade && (
                <div
                  style={{
                    padding: "16px",
                    backgroundColor: "#f0f9ff",
                    border: "1px solid #bae6fd",
                    borderRadius: "8px",
                  }}
                >
                  <div
                    style={{
                      fontSize: "12px",
                      fontWeight: "600",
                      color: "#0369a1",
                      textTransform: "uppercase",
                      marginBottom: "8px",
                    }}
                  >
                    1 Shade Lighter (Recommended for Concealer)
                  </div>
                  <div style={{ marginBottom: "4px" }}>
                    <strong>
                      {result.product_match.lighterShade.brandName} -{" "}
                      {result.product_match.lighterShade.productName}
                    </strong>
                  </div>
                  <div style={{ color: "#6b7280", marginBottom: "4px" }}>
                    Shade: {result.product_match.lighterShade.shadeName}
                  </div>
                  <div style={{ color: "#6b7280", marginBottom: "12px" }}>
                    Price: {result.product_match.lighterShade.price}
                  </div>
                  <a
                    href={result.product_match.lighterShade.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    style={{
                      color: "#2563eb",
                      textDecoration: "none",
                      fontWeight: "500",
                    }}
                  >
                    View Product →
                  </a>
                </div>
              )}
            </div>
          )}

          {!result.product_match && (
            <p style={{ color: "#6b7280" }}>
              No product matches found. Please try another image.
            </p>
          )}
        </div>
      )}

      {/* No Face Detected */}
      {result && !result.primary_hex && (
        <div
          style={{
            padding: "12px",
            backgroundColor: "#fff3cd",
            border: "1px solid #ffc107",
            borderRadius: "8px",
            color: "#856404",
          }}
        >
          No face detected. Please try another photo with a clear view of your face.
        </div>
      )}
    </div>
  );
}

// Property Controls for Framer
addPropertyControls(SkinToneAnalyzer, {
  // You can add custom controls here if needed
  // For example, to make the API URL configurable:
  // apiUrl: {
  //   type: ControlType.String,
  //   defaultValue: API_URL,
  //   title: "API URL",
  // },
});
```

### Step 2: Configure the API URL

Replace `https://your-api-domain.com/api/analyze_base64` with your actual API endpoint URL.

## Option 2: Using Framer's Override with Fetch

If you prefer to use Framer's built-in components, you can create an override:

```tsx
import { Override } from "framer";

const API_URL = "https://your-api-domain.com/api/analyze_base64";

export const AnalyzeOnUpload: Override = (props) => {
  const handleImageChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onloadend = async () => {
      const base64 = reader.result as string;
      
      try {
        const response = await fetch(API_URL, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ image: base64 }),
        });
        
        const data = await response.json();
        // Handle the result data here
        console.log(data);
      } catch (error) {
        console.error("Error:", error);
      }
    };
    reader.readAsDataURL(file);
  };

  return {
    onChange: handleImageChange,
  };
};
```

## API Response Format

The API returns the following JSON structure:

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

## Deployment

### Option A: Deploy to Heroku

1. Install Heroku CLI
2. Create a `Procfile`:
   ```
   web: gunicorn src.webapp.wsgi:application
   ```
3. Deploy:
   ```bash
   heroku create your-app-name
   git push heroku main
   ```

### Option B: Deploy to Railway

1. Connect your GitHub repo to Railway
2. Set build command: `pip install -r requirements-web.txt`
3. Set start command: `gunicorn src.webapp.wsgi:application`
4. Set port: Railway automatically sets `PORT` environment variable

### Option C: Deploy to Render

1. Create a new Web Service
2. Use `requirements-web.txt` for dependencies
3. Build command: `pip install -r requirements-web.txt`
4. Start command: `gunicorn src.webapp.wsgi:application`

### Option D: Deploy to AWS/GCP/Azure

Follow your cloud provider's instructions for deploying Flask applications with Gunicorn.

## Testing Locally

Before deploying, test your API locally:

```bash
# Install dependencies
pip install -r requirements-web.txt

# Run the server
python src/webapp/app.py

# Or with gunicorn for production-like testing
gunicorn src.webapp.wsgi:application --bind 0.0.0.0:8000
```

Then test with curl:

```bash
curl -X POST http://localhost:8000/api/analyze_base64 \
  -H "Content-Type: application/json" \
  -d '{"image": "data:image/png;base64,YOUR_BASE64_STRING_HERE"}'
```

## CORS Configuration

The API already has CORS enabled for `/api/*` endpoints, so it should work from any domain. If you need to restrict it:

```python
# In src/webapp/app.py
CORS(app, resources={r"/api/*": {
    "origins": ["https://your-framer-site.framer.website", "https://your-custom-domain.com"]
}})
```

## Troubleshooting

1. **CORS Errors**: Make sure CORS is properly configured in `app.py`
2. **API Not Responding**: Check that your server is running and accessible
3. **Image Upload Fails**: Ensure the base64 string includes the data URL prefix or is stripped correctly
4. **No Face Detected**: The image must contain a detectable face - try better lighting or a different angle

## Next Steps

1. Deploy your API to a hosting service
2. Update the API URL in your Framer component
3. Customize the UI to match your brand
4. Test thoroughly with various images
5. Consider adding loading states and error handling improvements

