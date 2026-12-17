# liquid-glass-gl

**WebGL2 optical Liquid Glass & spring-physics UI controls for the web.**

Zero dependencies · **9.7 KiB brotli** (`10.8 KiB` gzip) · Designed for smooth 60 fps across **Safari, iOS, Chrome, and Firefox** with automatic DOM fallback when WebGL2 is unavailable.

![Liquid Glass interactive showcase](./media/demo-desktop-spectrum-drag.png)

[Live interactive demo](https://whiteteebhf.github.io/liquid-glass-gl/demo/) · [Watch the 20-second 4:5 showcase loop](./media/liquid-glass-hype-4x5.mp4) · [View 16 frames](./media/hype-contact-sheet.jpg) · [Render it locally](./scripts/render-hype.py)

The showcase loop frames `liquid-glass-gl` in floating transparent overlay mode (`transparent: true, syncRect: true`) inside a centered rounded stage, driving the real pointer handlers at `1×` spring physics to show discrete tap-glides, continuous full-bar dragging, elastic overscroll, and a slow middle-icon lens refraction scrub. Running `scripts/render-hype.py` defaults to the built-in `Night`, `Type`, and `Spectrum` backdrops; pass `--forest-video /path/to/loop.mp4` to blend a 24 fps (or any fps) looping video backdrop into the 60 fps output.

## Why WebGL2 instead of CSS `backdrop-filter` or SVG filters?

Most web "Liquid Glass" demos rely on CSS `backdrop-filter: blur()` (blur only—no edge refraction or chromatic dispersion) or Chrome-only `backdrop-filter: url(#svg-filter)` (which degrades in Safari/iOS and Firefox).

`liquid-glass-gl` renders a dedicated **two-pass WebGL2 optical pipeline**:

- **Dual-depth Snell refraction:** `n = 1.46` outer plate bevel + `n = 1.49` lifted capsule meniscus that reverses edge detail at the rim and convex-magnifies the center.
- **7-tap tangential cone chromatic dispersion:** Smooth RGB spectral fringing along the curved rim without noisy single-tap aliasing.
- **Environment-responsive Fresnel lighting:** Adapts surface luminance and rim catchlights across dark (`Workspace`, `Earthrise`, `Night`) and bright porcelain (`Type`, `Daylight`) backdrops.
- **Independent glyph refraction:** Icons and labels rasterize synchronously into a zero-asset `R8` GPU atlas and warp/magnify independently inside the moving droplet.
- **Spring physics & elastic overscroll:** Velocity-driven horizontal stretch-and-squish, rubber-band edge resistance, and an optional floating companion glass action orb.
- **Lean runtime design:** Deferred post-paint boot (`KHR_parallel_shader_compile`), Pass-1 FBO plate caching, resting 2-tap fragment fast-path, `IntersectionObserver` + `visibilitychange` idle-zero `rAF`, automatic `<video>` sync via `requestVideoFrameCallback`, and progressive DOM fallback when WebGL2 is unavailable.

## Bundle Weight

| Artifact | Raw | Gzip | Brotli |
|---|---:|---:|---:|
| `dist/liquid-glass.esm.min.js` | 23,797 B | 11,017 B (`10.8 KiB`) | **9,956 B (`9.7 KiB`)** |
| `dist/liquid-glass.umd.min.js` | 24,092 B | 11,132 B (`10.9 KiB`) | **10,061 B (`9.8 KiB`)** |
| `src/liquid-glass.js` (readable) | 41,335 B | 13,894 B (`13.6 KiB`) | 12,464 B (`12.2 KiB`) |

Zero runtime dependencies. Zero bundled PNGs or sprite sheets.

## Run the Interactive Demo

```bash
python3 -m http.server 4173
# Open http://localhost:4173/demo/
```

Press and hold any tab, drag across the capsule, scroll the backdrop vertically, switch between the 6 presets (`Workspace`, `Earthrise`, `Spectrum`, `Type`, `Daylight`, `Night`), toggle `0.35×` slow motion, or open **Tune** to adjust optical constants live.

## Using With an AI Coding Agent

Handing this repository to Claude Code, Codex, Cursor, or Gemini? Point your agent to:

- [`llms.txt`](./llms.txt) — concise integration playbook with the exact WebGL2 rules (`source` media wiring, `transparent + syncRect` floating alignment, aspect-ratio locking, font atlas refresh, StrictMode `destroy()`, supported SVG subset, and mobile WebGL context limits).
- [`examples/react-tabs.tsx`](./examples/react-tabs.tsx) — StrictMode-safe React / Next.js (`'use client'`) wrapper component.
- [`examples/floating-hero-nav.html`](./examples/floating-hero-nav.html) — minimal floating transparent text navbar locked live over an animated `<canvas>`.

## Installation & Quick Start

### 1. Package install (ESM / Vite / Next.js / bundlers)

```bash
npm install liquid-glass-gl
```

```html
<div style="position: relative; width: 640px; height: 360px; overflow: hidden;">
  <img id="hero-bg" src="/hero.jpg" crossorigin="anonymous" alt=""
       style="position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover;">
  <nav id="tabs" aria-label="Primary navigation"
       style="position: absolute; left: 50%; bottom: 24px; transform: translateX(-50%); width: min(460px, 90%);">
    <button type="button" aria-current="page">Overview</button>
    <button type="button">Features</button>
    <button type="button">Pricing</button>
  </nav>
</div>

<script type="module">
  import createLiquidGlass from 'liquid-glass-gl';

  const nav = document.getElementById('tabs');
  const glass = createLiquidGlass(nav, {
    source: document.getElementById('hero-bg'),
    transparent: true,
    syncRect: true,
    textLabels: true,
    hoverSlide: true,
    mode: 'dark',
    onSelect(index, el) {
      console.log('Selected:', index, el.textContent.trim());
    },
  });

  nav.style.aspectRatio = `${glass.dimensions.width} / ${glass.dimensions.height}`;
  document.fonts?.ready.then(() => glass.refreshAtlas());
</script>
```

### 2. Local checkout (no build step)

Import directly from `./dist/liquid-glass.esm.min.js` (or `./src/liquid-glass.js`) over any local HTTP server (`npm run dev`).

### 3. Classic `<script>` tag (UMD global)

```html
<script src="./dist/liquid-glass.umd.min.js"></script>
<script>
  const glass = window.createLiquidGlass(document.getElementById('tabs'), {
    source: document.getElementById('hero-bg'),
    transparent: true,
    syncRect: true,
    textLabels: true,
  });
</script>
```

## API

`createLiquidGlass(container, options?)` returns a `LiquidGlassInstance`.

### Key Options

- **Construction-time options** (require `destroy()` + recreate to change): `tabs`, `actionButton`, `textLabels` (`false`), `pitch` (`212` icon / `464` text), `fixedSize` (`null`).
- **Mutable runtime options** (updatable via `instance.state` or `setSource(el, cfg)`): `source` (`null`), `mode` (`'dark'`), `scrollY` (`0`), `scrollWrap` (`true`), `refraction` (`1`), `dispersion` (`1`), `rim` (`1`), `elasticity` (`1`), `speed` (`1`), `accent` (iOS blue RGB `[0..1]`), `transparent` (`false`), `syncRect` (`false`), `hoverSlide` (`false`), `dprCap` (`2.25`), `hold` (`false`), `outline` (`false`), `font`, `atlas`.
- **Callbacks:** `onSelect(index, el)`, `onAction(el)`, `onUnsupported(err)`.

### Properties & Methods

- `state`, `stats`, `canvas`, `centers`, `dimensions` (`{ width, height }`), `ready`, `supported`, `selected`, `pose`
- `wake()` — schedule a render frame after mutating `instance.state`.
- `select(index, silent?)` — spring-glide to a tab (`silent = true` clears pending gestures and skips `onSelect`).
- `setSource(el, cfg?)` — swap the backing `<img>`, `<video>`, `<canvas>`, or `null` (reverts to neutral dark placeholder) and optional runtime state fields. Automatically waits for unloaded `<img>` elements to finish decoding.
- `setScroll(y)` — set vertical backdrop scroll offset in source pixels.
- `refreshAtlas()` — re-rasterize tab SVGs/labels into the `R8` glyph texture (e.g. after web fonts load or labels change).
- `setAtlas(img)` — supply a custom pre-rendered glyph atlas image or canvas.
- `step(dtSeconds)` / `renderPose(pose | null)` — deterministic physics stepping and manual pose override for tests or scripted choreography.
- `pulseAction(held)` — programmatically press or release the optional companion orb.
- `destroy()` — removes listeners, observers, textures, framebuffers, restores original DOM styles/attributes, and releases the WebGL2 context.

Full TypeScript definitions live in [`types/index.d.ts`](./types/index.d.ts).

## Honest Architectural Limits

1. **Owned backing layer required:** WebGL2 cannot read arbitrary live HTML DOM pixels behind a canvas for browser security reasons. Feed `source` an `<img>`, `<video>`, or `<canvas>` (using `syncRect: true` for centered `object-fit: cover` alignment).
2. **Use sparingly per page (1–2 signature controls):** Mobile browsers cap simultaneous WebGL contexts (~8–16). Keep Liquid Glass on signature navigation or hero controls rather than repeating per-row chips.
3. **CORS on local `file://`:** Serve via any local HTTP server (`npm run dev` / `python3 -m http.server`) so `gl.texImage2D` can sample sibling images/videos without browser taint errors.
4. **Supported inline SVG subset:** Built-in SVG rasterization renders `<path>`, `<circle>`, `<rect>`, `<line>`, `<polyline>`, and `<polygon>` using `viewBox`, `fill`, `stroke`, `stroke-width`, `data-active-icon`, and `data-cut`.

## Showcase Renderer Prerequisites

`scripts/render-hype.py` uses `uv` (Playwright + Pillow), Google Chrome, `ffmpeg`, and `ffprobe`:

```bash
uv run scripts/render-hype.py                          # Built-in Night / Type / Spectrum
uv run scripts/render-hype.py --forest-video loop.mp4  # Optional looping video for Acts 1 & 4
```

## Credits & Licensing

- **Code (`src/`, `dist/`, `types/`, `examples/`, `demo/index.html`, `scripts/`):** [MIT License](./LICENSE).
- ***Earthrise* demo backdrop (`demo/earthrise.jpg`):** NASA / Lunar Orbiter Image Recovery Project (Public Domain).
- **Showcase media (`media/`):** Rendered showcase previews excluded from the npm package tarball.
