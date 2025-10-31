/**
 * Framer Component: Skin Tone Analyzer
 * 
 * Instructions:
 * 1. Copy this entire file
 * 2. In Framer, add a "Code Component" 
 * 3. Paste this code
 * 4. Replace YOUR_API_URL below with your deployed API endpoint
 * 5. Customize styling to match your brand
 */

import React, { useState } from "react";
import { addPropertyControls, ControlType } from "framer";

// ⚠️ IMPORTANT: Replace with your deployed API URL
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

    // Check file size (max 10MB)
    if (file.size > 10 * 1024 * 1024) {
      setError("Image size must be less than 10MB");
      return;
    }

    // Convert to base64
    const reader = new FileReader();
    reader.onloadend = async () => {
      const base64String = reader.result as string;
      setImage(base64String);
      await analyzeImage(base64String);
    };
    reader.onerror = () => {
      setError("Failed to read image file");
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
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.error || `Server error: ${response.status}`);
      }

      const data: AnalysisResult = await response.json();
      
      if (data.error) {
        setError(data.error);
      } else {
        setResult(data);
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Failed to connect to server. Please check your API URL."
      );
    } finally {
      setLoading(false);
    }
  };

  const reset = () => {
    setImage(null);
    setResult(null);
    setError(null);
    setLoading(false);
  };

  return (
    <div
      style={{
        padding: "24px",
        maxWidth: "700px",
        margin: "0 auto",
        fontFamily: "system-ui, -apple-system, sans-serif",
      }}
    >
      <h2 style={{ marginBottom: "8px", fontSize: "24px", fontWeight: "600" }}>
        Find Your Perfect Concealer Match
      </h2>
      <p style={{ color: "#6b7280", marginBottom: "24px", fontSize: "14px" }}>
        Upload a photo of your face to get personalized concealer recommendations
      </p>

      {/* Upload Section */}
      <div style={{ marginBottom: "24px" }}>
        {!image ? (
          <label
            style={{
              display: "block",
              padding: "16px",
              border: "2px dashed #cbd5e1",
              borderRadius: "12px",
              textAlign: "center",
              cursor: loading ? "not-allowed" : "pointer",
              backgroundColor: loading ? "#f3f4f6" : "#ffffff",
              transition: "all 0.2s",
            }}
          >
            <input
              type="file"
              accept="image/*"
              onChange={handleImageUpload}
              disabled={loading}
              style={{ display: "none" }}
            />
            <div>
              {loading ? (
                <span>Processing...</span>
              ) : (
                <>
                  <span style={{ fontSize: "16px", fontWeight: "500" }}>
                    📸 Upload Photo
                  </span>
                  <div
                    style={{
                      fontSize: "12px",
                      color: "#6b7280",
                      marginTop: "4px",
                    }}
                  >
                    Click or drag an image here
                  </div>
                </>
              )}
            </div>
          </label>
        ) : (
          <div style={{ position: "relative" }}>
            <img
              src={image}
              alt="Uploaded"
              style={{
                width: "100%",
                maxHeight: "300px",
                objectFit: "contain",
                borderRadius: "8px",
                border: "1px solid #e5e7eb",
              }}
            />
            {!loading && (
              <button
                onClick={reset}
                style={{
                  position: "absolute",
                  top: "8px",
                  right: "8px",
                  padding: "6px 12px",
                  backgroundColor: "rgba(0,0,0,0.7)",
                  color: "white",
                  border: "none",
                  borderRadius: "6px",
                  cursor: "pointer",
                  fontSize: "12px",
                }}
              >
                Change Photo
              </button>
            )}
          </div>
        )}
      </div>

      {/* Loading State */}
      {loading && (
        <div
          style={{
            textAlign: "center",
            padding: "40px",
            color: "#6b7280",
          }}
        >
          <div
            style={{
              display: "inline-block",
              width: "40px",
              height: "40px",
              border: "4px solid #f3f4f6",
              borderTop: "4px solid #2563eb",
              borderRadius: "50%",
              animation: "spin 1s linear infinite",
            }}
          />
          <p style={{ marginTop: "16px" }}>Analyzing your skin tone...</p>
        </div>
      )}

      {/* Error State */}
      {error && !loading && (
        <div
          style={{
            padding: "16px",
            backgroundColor: "#fef2f2",
            border: "1px solid #fecaca",
            borderRadius: "8px",
            color: "#991b1b",
            marginBottom: "16px",
          }}
        >
          <strong>Error:</strong> {error}
        </div>
      )}

      {/* Results */}
      {result && result.primary_hex && !loading && (
        <div style={{ marginTop: "24px" }}>
          {/* Skin Tone Display */}
          <div
            style={{
              padding: "20px",
              backgroundColor: "#f8fafc",
              borderRadius: "12px",
              marginBottom: "24px",
            }}
          >
            <h3
              style={{
                marginTop: 0,
                marginBottom: "16px",
                fontSize: "18px",
                fontWeight: "600",
              }}
            >
              Detected Skin Tone
            </h3>
            <div style={{ display: "flex", alignItems: "center", gap: "16px" }}>
              <div
                style={{
                  width: "80px",
                  height: "80px",
                  borderRadius: "12px",
                  backgroundColor: result.primary_hex,
                  border: "2px solid #e5e7eb",
                  boxShadow: "0 2px 8px rgba(0,0,0,0.1)",
                }}
              />
              <div>
                <code
                  style={{
                    fontSize: "20px",
                    fontWeight: "bold",
                    color: "#111827",
                  }}
                >
                  {result.primary_hex}
                </code>
                {result.all_faces[0]?.accuracy && (
                  <div style={{ fontSize: "12px", color: "#6b7280", marginTop: "4px" }}>
                    Accuracy: {result.all_faces[0].accuracy}%
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Product Recommendations */}
          {result.product_match && (
            <div>
              <h3
                style={{
                  marginBottom: "16px",
                  fontSize: "20px",
                  fontWeight: "600",
                }}
              >
                Recommended Products
              </h3>

              {/* Matched Shade */}
              <div
                style={{
                  padding: "20px",
                  backgroundColor: "#ffffff",
                  border: "1px solid #e5e7eb",
                  borderRadius: "12px",
                  marginBottom: "16px",
                }}
              >
                <div
                  style={{
                    fontSize: "11px",
                    fontWeight: "700",
                    color: "#6b7280",
                    textTransform: "uppercase",
                    letterSpacing: "0.05em",
                    marginBottom: "12px",
                  }}
                >
                  Match
                </div>
                <div
                  style={{
                    fontSize: "16px",
                    fontWeight: "600",
                    marginBottom: "8px",
                  }}
                >
                  {result.product_match.brandName} -{" "}
                  {result.product_match.productName}
                </div>
                <div
                  style={{
                    color: "#6b7280",
                    marginBottom: "4px",
                    fontSize: "14px",
                  }}
                >
                  <strong>Shade:</strong> {result.product_match.shadeName}
                </div>
                <div
                  style={{
                    color: "#6b7280",
                    marginBottom: "16px",
                    fontSize: "14px",
                  }}
                >
                  <strong>Price:</strong> {result.product_match.price}
                </div>
                <a
                  href={result.product_match.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  style={{
                    display: "inline-block",
                    padding: "10px 20px",
                    backgroundColor: "#111827",
                    color: "white",
                    textDecoration: "none",
                    borderRadius: "8px",
                    fontWeight: "500",
                    fontSize: "14px",
                    transition: "background-color 0.2s",
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.backgroundColor = "#374151";
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.backgroundColor = "#111827";
                  }}
                >
                  View Product →
                </a>
              </div>

              {/* Lighter Shade */}
              {result.product_match.lighterShade && (
                <div
                  style={{
                    padding: "20px",
                    backgroundColor: "#f0f9ff",
                    border: "2px solid #bae6fd",
                    borderRadius: "12px",
                  }}
                >
                  <div
                    style={{
                      fontSize: "11px",
                      fontWeight: "700",
                      color: "#0369a1",
                      textTransform: "uppercase",
                      letterSpacing: "0.05em",
                      marginBottom: "12px",
                    }}
                  >
                    ⭐ 1 Shade Lighter (Recommended for Concealer)
                  </div>
                  <div
                    style={{
                      fontSize: "16px",
                      fontWeight: "600",
                      marginBottom: "8px",
                    }}
                  >
                    {result.product_match.lighterShade.brandName} -{" "}
                    {result.product_match.lighterShade.productName}
                  </div>
                  <div
                    style={{
                      color: "#6b7280",
                      marginBottom: "4px",
                      fontSize: "14px",
                    }}
                  >
                    <strong>Shade:</strong>{" "}
                    {result.product_match.lighterShade.shadeName}
                  </div>
                  <div
                    style={{
                      color: "#6b7280",
                      marginBottom: "16px",
                      fontSize: "14px",
                    }}
                  >
                    <strong>Price:</strong>{" "}
                    {result.product_match.lighterShade.price}
                  </div>
                  <a
                    href={result.product_match.lighterShade.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    style={{
                      display: "inline-block",
                      padding: "10px 20px",
                      backgroundColor: "#0369a1",
                      color: "white",
                      textDecoration: "none",
                      borderRadius: "8px",
                      fontWeight: "500",
                      fontSize: "14px",
                      transition: "background-color 0.2s",
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.backgroundColor = "#075985";
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.backgroundColor = "#0369a1";
                    }}
                  >
                    View Product →
                  </a>
                </div>
              )}
            </div>
          )}

          {!result.product_match && (
            <div
              style={{
                padding: "16px",
                backgroundColor: "#fff3cd",
                border: "1px solid #ffc107",
                borderRadius: "8px",
                color: "#856404",
              }}
            >
              No product matches found. Please try another image with better
              lighting.
            </div>
          )}
        </div>
      )}

      {/* No Face Detected */}
      {result && !result.primary_hex && !loading && (
        <div
          style={{
            padding: "16px",
            backgroundColor: "#fff3cd",
            border: "1px solid #ffc107",
            borderRadius: "8px",
            color: "#856404",
          }}
        >
          <strong>No face detected.</strong> Please try another photo with a
          clear view of your face in good lighting.
        </div>
      )}

      <style>{`
        @keyframes spin {
          0% { transform: rotate(0deg); }
          100% { transform: rotate(360deg); }
        }
      `}</style>
    </div>
  );
}

// Property Controls for Framer
addPropertyControls(SkinToneAnalyzer, {
  // Add custom property controls here if needed
});

// Default properties
SkinToneAnalyzer.defaultProps = {};

