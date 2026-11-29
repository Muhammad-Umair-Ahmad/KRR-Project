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

Open http://localhost:8000 for the full-screen intro, or http://localhost:8000/chat for the assistant.
The intro’s final **Open Kisan Assistant** button opens `/chat` as a separate page. The assistant is not
embedded beneath the welcome. `/explorer` preserves the earlier graph explorer, sowing planner,
LLM comparison and technical graph view. Without a frontend build, the backend falls back to that UI.
Node 22.12+ (or a newer supported release) is needed for the frontend toolchain.

For development, keep the backend running and use a second terminal:

```sh
npm --prefix web/frontend run dev
```

Vite prints its local URL and proxies `/api`, `/explorer` and `/static` to port 8000.
A standalone `vite preview` has no API proxy: use FastAPI for integrated production preview.

## Real-time 3D welcome

`HarvestWelcome.tsx` owns one native-scroll, CSS-sticky stage and a GSAP ScrollTrigger tween with
`scrub: 1`. Five instruction cards correspond to the five fifths of the scroll:

| Progress | Scene |
|---|---|
| 0–20% | Bare, layered floating soil block; studio/sun lighting, dust, gentle zoom |
| 20–40% | Seed falls and buries, soil depression opens/closes, instanced dirt bursts outward |
| 40–60% | Glossy 3D droplets fall and generate torus splashes; stem and two curved leaves emerge |
| 60–80% | Nutrient particles spiral; translucent 3D light cones appear; stalk and branches grow |
| 80–100% | Lush stylized cotton crop with cotton bolls, ambient sway, upward camera orbit, final chat button |

The diorama is procedural WebGL geometry. No SVG artwork, photograph, pre-rendered video, GLTF or flat
illustration stands in for the scene. A WebGL failure displays a text explanation and access to the
assistant. Standard interface icons and the wordmark remain vector UI elements.

`growthTimeline.ts` is a pure progress-to-state mapping. Seed, soil, water, branch/boll growth and camera
transforms are addressed directly from progress, without accumulating physics. Scrolling backward
therefore retraces them. Only dust drift and mature-plant sway use time. Chapter controls/replay move
native scroll; nothing intercepts the wheel or touch input, and the final chapter opens the assistant. System reduced motion retains actual 3D but freezes ambient motion and uses manual chapters.

`components/diorama/HarvestScene.tsx` builds the soil, plant, particles, lighting and perspective camera.
`geometry.ts` supplies the open-cap soil body, deformable surface and curved leaves. Soil pebbles, dirt,
water and nutrient particles use instancing. The complete scene is 13,184 triangles including every
particle instance, under the 15k budget. On-demand frames run for visible ambient motion and stop when
hidden/offscreen; DPR is capped at 1.5 desktop / 1 mobile, shadows at 1024 / 512. The 3D code loads as a
separate lazy chunk (~249KB gzip estimate). Compression estimates are not measured device performance;
FastAPI does not enable response compression by default. Actual Android FPS remains unmeasured.

Desktop instructions sit beside the diorama. Mobile instructions sit below its compact framing, above
large chapter controls. No 3D layer can intercept or cover the chat composer. The bilingual welcome
cues remain; this is not a claim of full Urdu understanding or live weather integration.

## Connected advisor

- `useAdvisor.ts`: session restoration, context persistence, serialized send/save/reset actions,
  conversation history, recoverable errors and crop-dependent context clearing.
- `FarmProfile.tsx`: backend context fields; collapsed initially on mobile.
- `DecisionMessage.tsx`: real candidates, exclusions, unknowns/conflicts, source records, criteria,
  optional checked explanation and RDF export. React escapes response text; source URLs must be HTTP(S).
- `styles.css`: Tailwind theme + responsive component styles and readable core text.

## Verification

```sh
npm --prefix web/frontend test
npm --prefix web/frontend run build
.venv/bin/python -m pytest -q
```

48 frontend tests cover lifecycle stages, real scene construction, seed depression, exact camera/plant
reversal, full-scene triangle budget, droplets, repeatable particles and the connected conversation.
`@react-three/test-renderer` mounts the actual scene graph and advances frames headlessly. Its CJS Three
instance is matched in `vitest.config.ts`; production uses Vite's normal ESM build. These tests do not
validate GPU shader appearance. Reports are in `results/audit/frontend_tests.json` and the HTTP audit.
Browser visual QA and device FPS remain unavailable because the computer-use browser host is unavailable.

Primary implementation references:
[React Three Fiber Canvas](https://r3f.docs.pmnd.rs/api/canvas),
[Three.js InstancedMesh](https://threejs.org/docs/pages/InstancedMesh.html),
[GSAP ScrollTrigger](https://gsap.com/docs/v3/Plugins/ScrollTrigger/),
[React Three test renderer](https://r3f.docs.pmnd.rs/api/testing),
[Tailwind with Vite](https://tailwindcss.com/docs/installation/using-vite).


## Full-screen intro and separate chat

The root `/` always opens the full-screen intro, including on return visits. The earlier completion
preference is ignored. The intro has no shared header, footer, navigation bar, early chat link or chapter
navigation strip. A small non-interactive wordmark, progress markers and keyboard-friendly chapter/pause
controls remain inside the viewport. The only chat link appears in the final chapter. `/chat` is directly
addressable and retains its navigation, saved farm context and animated companion. `/?welcome=1` remains
a compatible replay link. `App.tsx` lazy-loads the two pages separately; FastAPI serves direct refreshes.

`intro.css` controls the edge-to-edge composition. Its mobile grid separates the 3D scene, reading text
and small controls. `FallingSeed` now uses a sculpted, vertex-colored shell, a raised seam and hilum
instead of a scaled sphere. A gravity-shaped fall, restrained soil burst and a seed-focused camera dolly
make the planting event more legible. Soil colors blend across layers, the surface has irregular grain,
leaves have fuller curvature, cotton bolls have smoother geometry and droplets use a teardrop profile.
Lighting has a warmer key, softer fill and less pronounced light cones. These changes are procedural;
there are no model or texture downloads. The complete geometry is 13,184 triangles including all instances.

The chat page’s `ChatGarden.tsx` reuses the mature crop with gentle sway/orbit, circulating particles,
pause and reduced-motion handling. It stays away from messages and the composer. Existing citations,
RDF exports and session APIs are unchanged.

## Usability pass

`src/usability.css` is the final shared reading/ergonomic layer. Welcome, chat and research have distinct
identities with consistent navigation. Plain-language evidence states, explicit source buttons and a
separate technical disclosure reduce jargon in the conversation. The mobile welcome reflows its scene
and instructions rather than overlaying reading text. Enter behavior is documented and differs between
mobile (new line) and desktop (send); clearing requires an explicit final action. The research tabs are
keyboard-operable before data finishes loading. See `docs/usability.md` at the repository root for the
behavior map and verification limits. Tests check critical palette tokens, not full accessibility
conformance. Final browser/device and farmer testing remain necessary.


## Full-screen chat workspace

`ChatWorkspace.tsx` replaces the document-style chat header/footer with a 100dvh application shell.
The desktop sidebar provides Home & introduction (`/`), Chat assistant (`/chat`, active) and Research lab.
On mobile, Menu opens a native modal navigation drawer with Close, Escape dismissal and focus return.
The conversation scrolls within its pane while the composer stays at the bottom. The page itself has
no promotional footer or large introductory section. Short/keyboard-sized viewports prioritize the
composer and conversation. The viewport includes progressive `interactive-widget=resizes-content`.

Farm details open on demand: alongside chat on desktop, or as a dedicated panel on mobile with Back
to chat. This hides rather than unmounts the conversation, preserving an unsent question while editing
context. Existing history, sources and RDF downloads retain the same APIs. The small animated garden
remains in the compact chat heading, with a 256px companion shadow map and pause/reduced-motion support.
`workspace.css` scopes these layout changes to `/chat`; the full-screen intro remains unchanged.
Tests cover sidebar destinations, active state, mobile menu focus/Escape and draft retention when
switching to farm details. Browser layout and keyboard/device rendering still need visual verification.


## Research lab workspace

`/explorer` uses `web/static/index.html`, `lab.css`, and `lab.js` alongside the existing
`app.js` and `farm.js` tools. The viewport shell has a desktop sidebar and native mobile
navigation dialog. Knowledge overview, Evidence search, Model comparison, Sowing planner
and Rule workbench remain directly addressable by hash. The overview separates live graph
counts from saved validation, symbolic reasoning, regression, TransE and LLM experiment reports.
Missing reports stay unrecorded; authored fixture agreement and automatic scores are explicitly
distinguished from independent agronomic accuracy. Tests exercise real static scripts for report
rendering, vertical tab navigation, mobile menu dismissal, focus restoration and tool selection.


## Crop investigations

`CropDoctorTools.tsx` provides optional photo upload/preview, current observation summary, fresh cases and saved-case selection. `useAdvisor` persists case/image state through existing sessions. `DecisionMessage` renders adaptive multilingual answer buttons, conditional next steps, possible causes and SPARQL details. `doctor.css` keeps these tools collapsible with large controls. Planning scope remains unchanged; FarmProfile also allows tomato/potato health cases. See [the end-to-end workflow](../../docs/crop_doctor.md).
