# GPT in Xcode: Build Skai SwiftUI App + Long Onboarding

Copy everything below the line into GPT in Xcode. The API base URL is already set to our Render backend.

---

Build a **SwiftUI iOS app** that uses our existing skin-tone API. Follow these requirements exactly.

## 1. What the app does

- **Name:** Skai (or "Skai – Skin Tone")
- **Core flow:** User takes or picks a photo of a face → app uploads it to our API → API returns a single skin-tone hex (e.g. `#c48f76`) and RGB → app shows the color (swatch), hex, and RGB.
- **No account required** for the main feature.

## 2. API contract (use this exactly)

- **Base URL:** `https://skai-vmn7.onrender.com`
- **Endpoint:** `POST https://skai-vmn7.onrender.com/analyze`
- **Content-Type:** `multipart/form-data`
- **Request header:** Send **`Accept: application/json`** so the server returns JSON (otherwise it returns HTML for the web UI).
- **Body:** One field only, named **`image`**, containing the image file (JPEG or PNG).
- **Success (HTTP 200):** JSON:
  - `hex` (String), e.g. `"#c48f76"`
  - `mean` (Object): `r`, `g`, `b` (Int)
  - `pixels` (Int) – number of skin pixels used
  - Optionally: `maskPreview` (String, base64 data URL), `debug` (Object) – ignore for v1 if you want.
- **Errors:** Any non-200 response body is JSON with:
  - `error` (String, required)
  - Optional: `details`, `hint`
  - Show `error` to the user; use `hint` if present for a friendlier message (e.g. "Try a clearer face image (frontal face, good lighting)").
- **Important:** Use **URLSession** (or Alamofire if you prefer) to build a proper multipart/form-data request with a single part named **`image`** and the image file as the body. Do not send JSON; the server expects multipart only.

## 3. Long onboarding (required)

Implement a **long, multi-step onboarding** that appears **only on first launch** (use `UserDefaults` or `@AppStorage` with a key like `"onboardingCompleted"`). After the user completes onboarding, set that flag and never show onboarding again unless they go to Settings and tap "Redo onboarding" (optional).

**Onboarding steps (in order):**

1. **Welcome**
   - App name/logo and one short line: e.g. "Discover your skin tone from a single photo."
   - Primary button: "Get started".

2. **What we do**
   - Title: e.g. "How it works"
   - 3 short bullet or numbered points:
     - Take or choose a photo of your face.
     - We analyze skin regions (privacy-friendly: we don’t store your photo).
     - You get a precise hex and RGB for your skin tone.
   - Button: "Next".

3. **Camera permission**
   - Title: e.g. "Camera access"
   - Short explanation: we need camera access so you can take a selfie for the best result; you can also pick from the photo library.
   - Button: "Allow camera" – on tap, **request camera permission** (AVFoundation). If already granted, just go to next step.
   - Secondary link/button: "Skip – I’ll use photos only" – goes to next step without requesting again.

4. **Photo library permission**
   - Title: e.g. "Photo library"
   - Short explanation: so you can choose an existing photo of your face.
   - Button: "Allow photo access" – **request photo library permission** (PHPicker / Photo library). If already granted, go to next step.
   - Secondary: "Skip" – go to next step.

5. **Tip for best results**
   - Title: e.g. "Best results"
   - 2–3 tips: e.g. "Face the camera", "Good lighting", "No heavy filters".
   - Button: "Continue".

6. **Ready**
   - Title: e.g. "You’re all set"
   - One line: e.g. "Add a photo to get your skin tone."
   - Button: "Start" – on tap, set `onboardingCompleted = true` and navigate to the **main screen** (photo capture/picker + result).

Use a **paged** or **stepped** UI (e.g. `TabView` with `.tabViewStyle(.page)` and a "Next" / "Get started" / "Start" button, or a custom stepper with dots). Show progress (e.g. "Step 2 of 6"). No need for skip-all; individual "Skip" only where specified above.

## 4. Main app screen (after onboarding)

- **Photo input:**  
  - Buttons or actions: "Take photo" (camera) and "Choose from library" (photo picker).  
  - Use `UIImagePickerController` (wrapped in UIViewControllerRepresentable) or `PHPickerViewController` for library and camera in SwiftUI.
- **Upload:**  
  - After user selects/captures an image, show a loading state ("Analyzing…") and **POST** the image to `POST https://skai-vmn7.onrender.com/analyze` as **multipart/form-data** with field name **`image`**, and set the request header **`Accept: application/json`**.
- **Result:**  
  - On success: show a **color swatch** (rectangle with `Color` from the hex), the **hex** string, and **RGB** (e.g. "R: 196, G: 143, B: 118"). Optional: copy-hex button.
  - On error: show the **`error`** string (and **`hint`** if present) in an alert or inline message.
- **Repeat:**  
  - Clear result and allow "Try another photo" so the user can send a new image without leaving the screen.

## 5. Technical requirements

- **Language:** Swift.
- **UI:** SwiftUI only (no UIKit for screens; use UIKit only for camera/picker wrappers if needed).
- **Minimum iOS:** 15 or 16 (you choose; state it in the project).
- **Permissions:** Add and explain in the project:
  - `NSCameraUsageDescription` – for taking a selfie.
  - `NSPhotoLibraryUsageDescription` (and if you use limited library, `NSPhotoLibraryAddUsageDescription` as needed).
- **API base URL:** Use `https://skai-vmn7.onrender.com`. Store in a single place (e.g. `Config.apiBaseURL` or a plist key). Request URL: **`{baseURL}/analyze`**. Set **`Accept: application/json`** on the request so the server returns JSON.
- **Networking:** Build the multipart request manually in URLSession (or use Alamofire). Ensure the boundary is correct and the part name is **`image`**.

## 6. Optional but nice

- **Settings screen:**  
  - Toggle or section to "Redo onboarding" (clears `onboardingCompleted` and presents onboarding again).  
  - Display current API base URL (read-only) for debugging.
- **Haptics:** Light success haptic when the result appears; error haptic on API failure.
- **Accessibility:** Labels for the color swatch (e.g. "Skin tone color: #c48f76") and buttons.

## 7. What you must output

- Step-by-step instructions to create a new SwiftUI app in Xcode and where to add each file (e.g. "Create new SwiftUI App target", "Add OnboardingView.swift", "Add SkinAPIClient.swift", "Add Config.swift with base URL").
- Full code for:
  - App entry point and main navigation (show onboarding vs main content based on `onboardingCompleted`).
  - All onboarding steps (all 6) with the exact flow and permission requests.
  - API client: one function that takes a `UIImage` (or `Data`), builds the multipart request to `{baseURL}/analyze` with field `image` and header `Accept: application/json`, and returns either the decoded success model or an error string (from `error` + `hint`).
  - Main screen: photo capture/pick, upload, loading, result (swatch + hex + RGB), error message, "Try another photo".
- Info.plist snippets for camera and photo library usage descriptions.
- No placeholder API URLs in the final code: use a clear constant like `Config.apiBaseURL` set to `https://skai-vmn7.onrender.com`, and request **`{baseURL}/analyze`** with header **`Accept: application/json`**.

## 8. Summary checklist for you (GPT)

- [ ] SwiftUI only for UI; UIKit only for camera/photo picker.
- [ ] Long onboarding: 6 steps (Welcome → How it works → Camera → Photo library → Best results → Ready), first-launch only, progress indicator.
- [ ] Camera and photo library permission requests during onboarding (with Skip).
- [ ] API: POST multipart/form-data to `https://skai-vmn7.onrender.com/analyze`, field name `image`, header `Accept: application/json`; parse `hex`, `mean`, `pixels`; show `error` and `hint` on failure.
- [ ] One config for base URL; append `/analyze` in the client.
- [ ] Main screen: take/choose photo → upload → show swatch + hex + RGB or error; "Try another photo".

Use `Config.apiBaseURL = "https://skai-vmn7.onrender.com"` and request **`{baseURL}/analyze`** with header **`Accept: application/json`**.

**Backend requirement:** The Flask app’s `/analyze` route must return **JSON** when the request includes `Accept: application/json` (same shape: `hex`, `mean`, `pixels`; errors as `error`, `hint`). Otherwise it can keep returning HTML for the web form.

**Test from Terminal:**
```bash
curl -i -X POST -H "Accept: application/json" -F "image=@/path/to/photo.jpg" https://skai-vmn7.onrender.com/analyze
```
Expect: `200` and JSON with `hex`, `mean`, `pixels` once the backend supports the header.
