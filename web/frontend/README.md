# Kisan Zindabad frontend

React + TypeScript, Tailwind CSS 4, Three.js / React Three Fiber and GSAP ScrollTrigger.
This frontend connects to the existing local FastAPI / RDF advisory engine. It contains no mock answers.
The reference photo informed the palette; the photograph itself is not used.

## Run the complete app

From the repository root, with Python dependencies installed:

```sh
npm --prefix web/frontend ci
npm --prefix web/frontend run build
.venv/bin/python web/server.py
```

Open http://localhost:8000. `/explorer` preserves the earlier graph explorer, sowing planner,
LLM comparison and technical graph view. Without a frontend build, the backend falls back to that UI.
Node 22.12+ (or a newer supported release) is needed for the frontend toolchain.

For frontend development, keep the backend running and use a second terminal:

```sh
npm --prefix web/frontend run dev
```

Vite prints its local URL and proxies `/api`, `/explorer` and `/static` to port 8000.
A standalone `vite preview` has no API proxy: use FastAPI to preview the integrated production app.

## Structure

- `Story.tsx`: hero → farming context → KRR/RAG explanation; chapter four is `Assistant.tsx`.
- `GrowingLeaf.tsx`: native-scroll GSAP timeline (`scrub: 1`), visibility management, reduced-motion,
  no-WebGL and context-loss fallbacks. No scroll interception, snapping or input-blocking overlay.
- `LeafCanvas.tsx` / `leafGeometry.ts`: procedural leaf and veins with morph targets, golden directional
  lighting and a cheap contact-occlusion patch. No model, texture downloads or SSAO render pass.
- `useAdvisor.ts`: opaque-session restoration, context persistence, serialized send/save/reset actions,
  conversation history, recoverable errors and crop-dependent context clearing.
- `FarmProfile.tsx`: the existing backend context fields; collapsed by default on mobile.
- `DecisionMessage.tsx`: actual candidates, exclusions, unknowns/conflicts, source records, criteria,
  optional checked explanation and RDF export. React escapes all response text; source URLs must be HTTP(S).
- `styles.css`: Tailwind theme + component styles, responsive layouts and outdoor-readable core text.

## Performance and access

The procedural botanical model is about 3.4k triangles, including vein tubes; a regression test caps the
model below 5k, comfortably below the requested 15k. The same model settles beside the assistant heading.
Only visible canvases are mounted; rendering is on demand and invalidated by the scroll timeline. There
is no continuous idle animation. Pixel ratio is capped at 1.5 on desktop and 1 on mobile; shadow maps
are 512px / 256px. The Three.js/R3F scene is a separate lazy chunk (~246KB gzip); the main UI is ~129KB
gzip, excluding fonts. Gzip values describe compression estimates, not a measured Android download or FPS.
FastAPI itself does not enable response compression by default.

Below 768px the leaf occupies a compact, non-sticky banner. It never overlays the question composer.
`prefers-reduced-motion` uses a static SVG and native jump navigation without animation. No WebGL,
a lost WebGL context, or a scene error also keeps a static botanical fallback. The same English/Urdu
welcome cues and crop names are shown throughout; the backend's Roman Urdu vocabulary remains limited.
This is not a claim of full Urdu translation or live weather support.

## Checks

```sh
npm --prefix web/frontend test
npm --prefix web/frontend run build
.venv/bin/python -m pytest -q
```

Frontend tests cover geometry/morph integrity, triangle budget, safe source links, API errors, session
restoration, missing-session recovery, interrupted connections, duplicate sends, crop resets, deletion,
source disclosure and candidate actions. HTTP audit: `results/audit/redesign_http.json`.
Browser visual verification was unavailable because the computer-use browser host is unavailable;
actual WebGL appearance, device FPS and final responsive visual QA still need a real device/browser.

Primary implementation references:
[React Three Fiber Canvas](https://r3f.docs.pmnd.rs/api/canvas),
[Three.js BufferGeometry](https://threejs.org/docs/pages/BufferGeometry.html),
[GSAP ScrollTrigger](https://gsap.com/docs/v3/Plugins/ScrollTrigger/),
[Tailwind with Vite](https://tailwindcss.com/docs/installation/using-vite).
