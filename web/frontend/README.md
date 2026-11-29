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

Open http://localhost:8000 for the first-visit welcome, or http://localhost:8000/chat for the assistant.
The welcome’s final **Get started** button opens `/chat` as a separate page. The assistant is not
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
| 80–100% | Lush stylized cotton crop with cotton bolls, ambient sway, upward camera orbit, Get started |

The diorama is procedural WebGL geometry. No SVG artwork, photograph, pre-rendered video, GLTF or flat
illustration stands in for the scene. A WebGL failure displays a text explanation and access to the
assistant. Standard interface icons and the wordmark remain vector UI elements.

`growthTimeline.ts` is a pure progress-to-state mapping. Seed, soil, water, branch/boll growth and camera
transforms are addressed directly from progress, without accumulating physics. Scrolling backward
therefore retraces them. Only dust drift and mature-plant sway use time. Chapter controls/replay move
native scroll; nothing intercepts the wheel or touch input, and the assistant can be reached immediately
with Skip. System reduced motion retains actual 3D but freezes ambient motion and uses manual chapters.

`components/diorama/HarvestScene.tsx` builds the soil, plant, particles, lighting and perspective camera.
`geometry.ts` supplies the open-cap soil body, deformable surface and curved leaves. Soil pebbles, dirt,
water and nutrient particles use instancing. The complete scene is 8,968 triangles including every
particle instance, under the 15k budget. On-demand frames run for visible ambient motion and stop when
hidden/offscreen; DPR is capped at 1.5 desktop / 1 mobile, shadows at 1024 / 512. The 3D code loads as a
separate lazy chunk (~248KB gzip estimate). Compression estimates are not measured device performance;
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

33 frontend tests cover lifecycle stages, real scene construction, seed depression, exact camera/plant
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


## Separate pages and returning visitors

`App.tsx` lazy-loads either the welcome (`/`) or the conversation (`/chat`), and assigns a distinct page
title and active navigation state. FastAPI explicitly serves `/chat`, so direct links and refresh work.
Opening chat records a browser-local `kisan-welcome-complete` flag. Returning to `/` then opens chat;
`/?welcome=1` always replays the introduction. Blocked local storage simply means the introduction
is shown again; direct `/chat` links still work. Clearing a farm conversation does not reset onboarding.

The chat page includes a miniature, animated 3D cotton garden (`ChatGarden.tsx`). It gently sways and
orbits, with stronger circulating knowledge particles while a question is being processed. It stays
beside the page heading, away from the messages and composer. Animation can be paused and respects
reduced motion; rendering stops when offscreen/hidden. Message-entry transitions are brief. All real
conversation state, citations and RDF exports retain the existing session APIs.

Welcome, Chat assistant and Research lab are visible navigation choices on mobile and desktop.
The dedicated chat page has one primary heading, a three-step usage guide, clearly labelled farm
fields, a distinct conversation area, warm source panels and separate technical reasoning details.
Core question/answer text is 14–16px; mobile fields use 16px to avoid focus zoom. Mobile tap targets
are at least 44px for the main controls. Actual device/browser visual QA remains unverified.


## Usability pass

`src/usability.css` is the final shared reading/ergonomic layer. Welcome, chat and research have distinct
identities with consistent navigation. Plain-language evidence states, explicit source buttons and a
separate technical disclosure reduce jargon in the conversation. The mobile welcome reflows its scene
and instructions rather than overlaying reading text. Enter behavior is documented and differs between
mobile (new line) and desktop (send); clearing requires an explicit final action. The research tabs are
keyboard-operable before data finishes loading. See `docs/usability.md` at the repository root for the
behavior map and verification limits. Tests check critical palette tokens, not full accessibility
conformance. Final browser/device and farmer testing remain necessary.
