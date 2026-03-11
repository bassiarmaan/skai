"use client";

import { useState } from "react";

export default function Home() {
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<{ hex: string; mean: { r: number; g: number; b: number }; pixels: number; maskPreview?: string; debug?: any } | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setResult(null);
    if (!file) return;
    const form = new FormData();
    form.append("image", file);
    setLoading(true);
    try {
      const res = await fetch("/api/skin", { method: "POST", body: form });
      const json = await res.json();
      if (!res.ok) {
        setError(json?.error || "Request failed");
      } else {
        setResult(json);
      }
    } catch (err: any) {
      setError(String(err?.message || err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-zinc-50 font-sans dark:bg-black">
      <main className="flex min-h-screen w-full max-w-2xl flex-col gap-8 items-stretch py-20 px-6 bg-white dark:bg-black">
        <h1 className="text-3xl font-semibold text-black dark:text-zinc-50">Skin Tone Hex Extractor</h1>

        <form onSubmit={onSubmit} className="flex flex-col gap-4">
          <input
            type="file"
            accept="image/*"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="block w-full text-sm text-zinc-900 file:mr-4 file:rounded-md file:border-0 file:bg-zinc-100 file:px-3 file:py-2 file:text-sm file:font-medium hover:file:bg-zinc-200 dark:text-zinc-100 dark:file:bg-zinc-800 dark:hover:file:bg-zinc-700"
          />
          <button
            type="submit"
            disabled={!file || loading}
            className="inline-flex items-center justify-center rounded-md bg-black px-4 py-2 text-white disabled:opacity-50 dark:bg-zinc-200 dark:text-black"
          >
            {loading ? "Processing..." : "Get Skin Hex"}
          </button>
        </form>

        {error && (
          <div className="rounded-md border border-red-200 bg-red-50 p-3 text-red-700 dark:border-red-900 dark:bg-red-950 dark:text-red-200">
            {error}
          </div>
        )}

        {result && (
          <div className="flex flex-col gap-4">
            <div className="flex items-center gap-4 rounded-md border border-zinc-200 p-4 dark:border-zinc-800">
              <div
                className="h-16 w-16 rounded-md border border-zinc-200 dark:border-zinc-700"
                style={{ backgroundColor: result.hex }}
              />
              <div className="text-zinc-800 dark:text-zinc-200">
                <div className="text-lg font-medium">{result.hex}</div>
                <div className="text-sm">RGB: {result.mean.r}, {result.mean.g}, {result.mean.b}</div>
                <div className="text-xs text-zinc-500">Pixels used: {result.pixels.toLocaleString()}</div>
                {result.debug && (
                  <div className="text-xs text-zinc-500 mt-1">
                    Skin Classes: {result.debug.usedSkinClasses?.length ? result.debug.usedSkinClasses.join(', ') : result.debug.skinClassId} | 
                    Pixels: {result.debug.skinScore?.toLocaleString() || 'N/A'}
                  </div>
                )}
              </div>
            </div>
            {result.maskPreview && (
              <div className="rounded-md border border-zinc-200 p-4 dark:border-zinc-800">
                <div className="text-sm font-medium text-zinc-800 dark:text-zinc-200 mb-2">Mask Visualization (for debugging)</div>
                <div className="text-xs text-zinc-500 mb-2">Each color represents a different class ID. Identify which colors correspond to skin regions.</div>
                <img 
                  src={result.maskPreview} 
                  alt="Face parsing mask" 
                  className="max-w-full h-auto rounded border border-zinc-200 dark:border-zinc-700 mb-3"
                />
                {result.debug?.topClasses && (
                  <div className="mt-3">
                    <div className="text-xs font-medium text-zinc-800 dark:text-zinc-200 mb-2">Color Legend (Top 20 Classes):</div>
                    <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-2 text-xs">
                      {result.debug.topClasses.slice(0, 20).map((cls: { class: number; pixels: number }) => {
                        // Recreate the same color mapping used in the mask
                        const classId = cls.class;
                        const r = (classId * 7) % 256;
                        const g = (classId * 11) % 256;
                        const b = (classId * 13) % 256;
                        const color = `rgb(${r}, ${g}, ${b})`;
                        return (
                          <div 
                            key={cls.class} 
                            className={`flex items-center gap-2 p-2 rounded border ${cls.class === result.debug?.skinClassId ? 'border-green-500 bg-green-50 dark:bg-green-950' : 'border-zinc-200 dark:border-zinc-700'}`}
                          >
                            <div 
                              className="w-6 h-6 rounded border border-zinc-300 dark:border-zinc-600 flex-shrink-0"
                              style={{ backgroundColor: color }}
                              title={`Class ${cls.class}`}
                            />
                            <div className="flex flex-col">
                              <div className="text-zinc-800 dark:text-zinc-200 font-medium">
                                Class {cls.class}
                                {(cls.class === result.debug?.skinClassId || result.debug?.usedSkinClasses?.includes(cls.class)) && (
                                  <span className="ml-1 text-green-600">✓ Skin</span>
                                )}
                              </div>
                              <div className="text-zinc-500 text-xs">{cls.pixels.toLocaleString()} px</div>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                    <div className="mt-2 text-xs text-zinc-500">
                      <strong>Tip:</strong> Look at the mask image above and find the colored regions that look like skin (cheeks, forehead, chin). 
                      Match those colors to the classes shown here to identify which class IDs represent skin.
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
