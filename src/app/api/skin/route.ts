import { NextRequest, NextResponse } from "next/server";
import Replicate from "replicate";
import sharp from "sharp";

// Adjust if model's skin id differs
const SKIN_CLASS_ID = 1; // Common mapping: 0=bg, 1=skin, 2=nose, ...

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(req: NextRequest) {
	try {
		const token = process.env.REPLICATE_API_TOKEN;
		if (!token) {
			return NextResponse.json({ error: "Missing REPLICATE_API_TOKEN on server" }, { status: 500 });
		}
		const contentType = req.headers.get("content-type") || "";
		if (!contentType.includes("multipart/form-data")) {
			return NextResponse.json({ error: "Expected multipart/form-data with field 'image'" }, { status: 400 });
		}

		const formData = await req.formData();
		const imageFile = formData.get("image");
		if (!imageFile || typeof (imageFile as any).arrayBuffer !== "function") {
			return NextResponse.json({ error: "Missing 'image' file" }, { status: 400 });
		}

		const imageArrayBuffer = await imageFile.arrayBuffer();
		const imageBuffer = Buffer.from(imageArrayBuffer);

		const replicate = new Replicate({ auth: token });
		const version = "656c2a0d1673fc1f7413046ad20c547958889cd2983ce9c14687e8f2a9946778";


		async function sleep(ms: number) {
			return new Promise((r) => setTimeout(r, ms));
		}

		// Create prediction and poll for completion
		const prediction = await replicate.predictions.create({
			version: version,
			input: { image: imageBuffer }
		});

		// Poll until completion (max 2 minutes)
		const maxWaitTime = 120000; // 2 minutes
		const pollInterval = 2000; // 2 seconds
		const startTime = Date.now();

		let output: any = null;
		while (Date.now() - startTime < maxWaitTime) {
			const updated = await replicate.predictions.get(prediction.id);
			
			if (updated.status === "succeeded") {
				output = updated.output;
				break;
			} else if (updated.status === "failed") {
				return NextResponse.json(
					{ error: "Prediction failed", details: updated.error || "Unknown error" },
					{ status: 500 }
				);
			} else if (updated.status === "canceled") {
				return NextResponse.json(
					{ error: "Prediction was canceled" },
					{ status: 500 }
				);
			}

			await sleep(pollInterval);
		}

		if (!output) {
			return NextResponse.json(
				{ error: "Prediction timed out", hint: "Try again with a smaller image" },
				{ status: 408 }
			);
		}

		// Resolve first output item to a URL and fetch as buffer
		const first = Array.isArray(output) ? output[0] : output;
		let maskUrl: string | null = null;
		if (first && typeof first === "object" && typeof (first as any).url === "function") {
			maskUrl = (first as any).url();
		} else if (typeof first === "string") {
			maskUrl = first;
		}
		if (!maskUrl) {
			return NextResponse.json({ error: "Unexpected model output format" }, { status: 502 });
		}

		const maskRes = await fetch(maskUrl);
		if (!maskRes.ok) {
			return NextResponse.json({ error: "Failed to download mask" }, { status: 502 });
		}
		const maskBuffer = Buffer.from(await maskRes.arrayBuffer());
		
		// For debugging: Convert mask to a visible image (each class ID as a different color)
		// This will help us visually identify which classes are skin
		const maskMetadata = await sharp(maskBuffer).metadata();
		if (!maskMetadata.width || !maskMetadata.height) {
			return NextResponse.json({ error: "Could not read mask metadata" }, { status: 400 });
		}
		
		// Create a colorized version of the mask for visualization
		// Each class ID gets a unique color so we can visually identify skin regions
		const maskRawData = await sharp(maskBuffer)
			.resize(maskMetadata.width, maskMetadata.height, { kernel: sharp.kernel.nearest })
			.greyscale()
			.raw()
			.toBuffer({ resolveWithObject: true });
		
		// Create colorized RGB version where each class ID has a distinct color
		const coloredMaskData = Buffer.alloc(maskMetadata.width * maskMetadata.height * 3);
		for (let i = 0; i < maskRawData.data.length; i++) {
			const classId = maskRawData.data[i];
			// Map class ID to RGB color using a color palette
			const r = (classId * 7) % 256;
			const g = (classId * 11) % 256;
			const b = (classId * 13) % 256;
			coloredMaskData[i * 3 + 0] = r;
			coloredMaskData[i * 3 + 1] = g;
			coloredMaskData[i * 3 + 2] = b;
		}
		
		// Convert to PNG
		const coloredMask = await sharp(coloredMaskData, {
			raw: {
				width: maskMetadata.width,
				height: maskMetadata.height,
				channels: 3
			}
		})
			.png()
			.toBuffer();
		
		// Convert to base64 for easy viewing in browser
		const maskBase64 = coloredMask.toString('base64');

		// Read original image and mask, align sizes
		const imageMeta = await sharp(imageBuffer).metadata();
		if (!imageMeta.width || !imageMeta.height) {
			return NextResponse.json({ error: "Could not read input image metadata" }, { status: 400 });
		}

		const width = imageMeta.width;
		const height = imageMeta.height;

		// Convert original image to RGB (3 channels, no alpha)
		const imageRaw = await sharp(imageBuffer)
			.resize(width, height)
			.removeAlpha()
			.raw()
			.toBuffer({ resolveWithObject: true });

		// Resize mask to the same size using nearest neighbor, then to 8-bit grayscale
		const maskRaw = await sharp(maskBuffer)
			.resize(width, height, { kernel: sharp.kernel.nearest })
			.greyscale()
			.raw()
			.toBuffer({ resolveWithObject: true });

		const imgBuf = imageRaw.data; // RGB
		const maskBuf = maskRaw.data; // 1 channel

		// Debug: Check what class IDs are actually in the mask
		const classCounts: { [key: number]: number } = {};
		for (let p = 0; p < maskBuf.length; p++) {
			const val = maskBuf[p];
			classCounts[val] = (classCounts[val] || 0) + 1;
		}
		
		// Auto-detect skin classes using YCbCr skin heuristic
		// 1) Pick candidate classes by pixel count (top N)
		const candidates = Object.keys(classCounts)
			.map(k => ({ classId: parseInt(k), pixels: classCounts[parseInt(k)] }))
			.filter(c => c.pixels >= 500) // ignore tiny blobs
			.sort((a, b) => b.pixels - a.pixels)
			.slice(0, 30);
		
        // 2) Score each candidate by fraction of pixels that fall in skin-like ranges
        //    YCbCr prior + warm RGB constraint helps exclude hair/shadows
        function toYCbCr(r: number, g: number, b: number) {
            const y = 0.299 * r + 0.587 * g + 0.114 * b;
            const cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b;
            const cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b;
            return { y, cb, cr };
        }

        // Per-pixel skin check combining YCbCr and warm RGB constraints
        function isSkinPixel(r: number, g: number, b: number) {
            const { y, cb, cr } = toYCbCr(r, g, b);
            const yOk = y >= 70 && y <= 245;              // avoid very dark hair/shadows and blown highlights
            const cbOk = cb >= 77 && cb <= 127;           // canonical skin cluster
            const crOk = cr >= 133 && cr <= 173;
            const warmRgb = r > g && g > b && (r - b) >= 12; // warm ordering and separation
            return yOk && cbOk && crOk && warmRgb;
        }

        const candidateScores: { [key: number]: { pixels: number; skinLike: number; sumY: number; sumYSkin: number } } = {};
        for (const c of candidates) candidateScores[c.classId] = { pixels: 0, skinLike: 0, sumY: 0, sumYSkin: 0 };

        for (let i = 0, p = 0; p < maskBuf.length; i += 3, p += 1) {
            const classId = maskBuf[p];
            const s = candidateScores[classId];
            if (s) {
                const r = imgBuf[i + 0];
                const g = imgBuf[i + 1];
                const b = imgBuf[i + 2];
                const { y } = toYCbCr(r, g, b);
                s.pixels++;
                s.sumY += y;
                if (isSkinPixel(r, g, b)) {
                    s.skinLike++;
                    s.sumYSkin += y;
                }
            }
        }
		
		// 3) Select classes with sufficient skin-likeness
        const selectedClasses: number[] = [];
        for (const c of candidates) {
            const s = candidateScores[c.classId];
            if (!s || s.pixels === 0) continue;
            const ratio = s.skinLike / s.pixels;
            const avgYSkin = s.skinLike > 0 ? s.sumYSkin / s.skinLike : 0;
            // Require decent ratio, enough pixels, and reasonable brightness of skin-like samples
            if (ratio >= 0.4 && s.pixels >= 1500 && avgYSkin >= 95) {
                selectedClasses.push(c.classId);
            }
        }
		// Fallback: if none selected, take the single best by ratio
		if (selectedClasses.length === 0 && candidates.length > 0) {
			let bestId = candidates[0].classId;
			let bestRatio = -1;
			for (const c of candidates) {
                const s = candidateScores[c.classId];
				if (s && s.pixels > 0) {
					const ratio = s.skinLike / s.pixels;
					if (ratio > bestRatio) { bestRatio = ratio; bestId = c.classId; }
				}
			}
			selectedClasses.push(bestId);
		}
		
        // 4) Gather RGB pixels from all selected classes, but keep only validated skin pixels
		const usedSkinClasses: number[] = selectedClasses;
		const allSkinPixels: number[] = [];
		for (let i = 0, p = 0; p < maskBuf.length; i += 3, p += 1) {
			const classId = maskBuf[p];
            if (usedSkinClasses.includes(classId)) {
                const r = imgBuf[i + 0];
                const g = imgBuf[i + 1];
                const b = imgBuf[i + 2];
                if (isSkinPixel(r, g, b)) {
                    allSkinPixels.push(r, g, b);
                }
			}
		}
		const totalSkinPixels = allSkinPixels.length / 3;
		let bestSkinId = usedSkinClasses[0] ?? -1;
        const bestSkinScore = usedSkinClasses.reduce((acc, id) => acc + (candidateScores[id]?.skinLike || 0), 0);
		
		let samplePixels: number[] = [];
		for (let i = 0; i < Math.min(30, allSkinPixels.length); i += 3) {
			samplePixels.push(allSkinPixels[i], allSkinPixels[i + 1], allSkinPixels[i + 2]);
		}
		
		// Calculate statistics for better skin tone detection
		const skinPixels = allSkinPixels;
		if (skinPixels.length === 0) {
			return NextResponse.json({ 
				error: "No skin pixels detected in mask", 
				hint: "Try a clearer face image (frontal face, good lighting)",
				debug: {
					candidates,
					candidateScores,
					classCounts: Object.keys(classCounts).map(k => ({ class: parseInt(k), pixels: classCounts[parseInt(k)] }))
				}
			}, { status: 422 });
		}
		
		// Extract R, G, B arrays
		const rValues: number[] = [];
		const gValues: number[] = [];
		const bValues: number[] = [];
		for (let i = 0; i < skinPixels.length; i += 3) {
			rValues.push(skinPixels[i]);
			gValues.push(skinPixels[i + 1]);
			bValues.push(skinPixels[i + 2]);
		}
		
		// Use trimmed mean for robust skin tone detection
		const sortedR = [...rValues].sort((a, b) => a - b);
		const sortedG = [...gValues].sort((a, b) => a - b);
		const sortedB = [...bValues].sort((a, b) => a - b);
		
		const trimPercent = 0.1;
		const trimCount = Math.floor(rValues.length * trimPercent);
		const trimmedR = sortedR.slice(trimCount, sortedR.length - trimCount);
		const trimmedG = sortedG.slice(trimCount, sortedG.length - trimCount);
		const trimmedB = sortedB.slice(trimCount, sortedB.length - trimCount);
		
		const meanR = Math.round(trimmedR.reduce((a, b) => a + b, 0) / trimmedR.length);
		const meanG = Math.round(trimmedG.reduce((a, b) => a + b, 0) / trimmedG.length);
		const meanB = Math.round(trimmedB.reduce((a, b) => a + b, 0) / trimmedB.length);
		const count = trimmedR.length;
		if (count === 0) {
			return NextResponse.json({ error: "No skin pixels after trimming" }, { status: 422 });
		}
		
		const toHex = (v: number) => v.toString(16).padStart(2, "0");
		const hex = `#${toHex(meanR)}${toHex(meanG)}${toHex(meanB)}`;

		// --- Undertone + ITA analysis ---
		// Converts RGB → CIE LAB (D65) then classifies undertone and skin depth.
		function analyzeUndertone(r: number, g: number, b: number) {
			const linearize = (c: number) => {
				c = c / 255;
				return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
			};
			const rl = linearize(r), gl = linearize(g), bl = linearize(b);

			// Linear RGB → XYZ (D65)
			const x = rl * 0.4124564 + gl * 0.3575761 + bl * 0.1804375;
			const y = rl * 0.2126729 + gl * 0.7151522 + bl * 0.0721750;
			const z = rl * 0.0193339 + gl * 0.1191920 + bl * 0.9503041;

			// XYZ → LAB (D65 reference white)
			const f = (t: number) => t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116;
			const fx = f(x / 0.95047), fy = f(y / 1.0), fz = f(z / 1.08883);
			const L = 116 * fy - 16;
			const aStar = 500 * (fx - fy);   // red–green axis
			const bStar = 200 * (fy - fz);   // yellow–blue axis

			// ITA (Individual Typology Angle) — cosmetic dermatology standard for skin depth
			const ita = Math.abs(bStar) < 1e-6
				? (L >= 50 ? 90 : -90)
				: (Math.atan2(L - 50, bStar) * 180) / Math.PI;

			let skin_depth: string;
			if (ita > 55) skin_depth = "very_light";
			else if (ita > 41) skin_depth = "light";
			else if (ita > 28) skin_depth = "intermediate";
			else if (ita > 10) skin_depth = "tan";
			else if (ita > -30) skin_depth = "brown";
			else skin_depth = "dark";

			// b*/a* ratio: warm = high b* (yellow), cool = high a* (pink/red)
			const safeA = Math.max(Math.abs(aStar), 0.5);
			const ratio = bStar / safeA;
			const undertone = ratio > 1.8 ? "warm" : ratio < 0.9 ? "cool" : "neutral";

			return {
				undertone,
				ita: Math.round(ita * 100) / 100,
				skin_depth,
				lab: { L: Math.round(L * 100) / 100, a: Math.round(aStar * 100) / 100, b: Math.round(bStar * 100) / 100 },
			};
		}

		const undertoneAnalysis = analyzeUndertone(meanR, meanG, meanB);

		return NextResponse.json({
			hex,
			mean: { r: meanR, g: meanG, b: meanB },
			pixels: count,
			undertone_analysis: undertoneAnalysis,
			method: "trimmed_mean_auto_skin",
			maskPreview: `data:image/png;base64,${maskBase64}`,
			debug: {
				usedSkinClasses,
				totalSkinPixels,
                candidateScores,
                thresholds: {
                    yMin: 70,
                    ySkinAvgMin: 95,
                    cbRange: [77, 127],
                    crRange: [133, 173],
                    warmRgb: true,
                    minPixelsPerClass: 1500,
                    minRatio: 0.4
                },
				classCounts: Object.keys(classCounts)
					.map(k => ({ class: parseInt(k), pixels: classCounts[parseInt(k)] }))
					.sort((a, b) => b.pixels - a.pixels)
					.slice(0, 20),
				samplePixels
			}
		});
	} catch (err: any) {
		return NextResponse.json({ error: "Server error", details: String(err?.message || err) }, { status: 500 });
	}
}
