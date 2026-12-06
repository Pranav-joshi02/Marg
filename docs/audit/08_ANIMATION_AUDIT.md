# Scroll-Driven Landing Page & Motion Audit

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

## 1. Asset & Frame Sequence Verification

- **Frame inventory**: `120` WebP frames (`frontend/public/frames/frame_000.webp` through `frame_119.webp`), matching `TOTAL_FRAMES = 120` in `frontend/src/landing.tsx`.
- **Dimensions & payload**: `1280 × 720` each, `7,782,418` bytes total (~7.4 MiB across all 120 frames).
- **Progressive loading & memory bounds**: `landing.tsx` requests frame `0` first, caps concurrent image loads to `3` (`pending.size >= 3`), loads immediate neighbors `[desired, desired + 1, desired - 1]`, and evicts cached frames more than 5 frames away while keeping frame `0` pinned.

## 2. Live Browser Scroll & Canvas Audit (`1440×900` & `390×844`)

- **Initial paint**: `.cinema-canvas` rendered non-blank imagery immediately (`canvasCount: 1`), `.cinema-track` height `3780 px` on desktop, `0` failed network requests (`HTTP 200` on all requested frames), `0` console errors.
- **Forward & reverse scroll**: Scrolling `.cinema-track` through `25%`, `50%`, `85%`, and `100%` loaded `44` frames progressively without white/black flashes, faded out `.cinema-intro-note` cleanly after frame 2, and reversed smoothly back to frame 0 with intro text restored.
- **Aspect ratio & framing**: Desktop uses `coverScale` for wide viewports (`1.25 <= aspect <= 2.05`); portrait/mobile (`390×844`) uses `containScale * 0.98` so construction machinery stays centered and uncropped.
- **Reduced motion & accessibility**: `landing.tsx` checks `prefers-reduced-motion: reduce` inside `stepAnimation` (pinning to frame `0` with immediate opacity), `styles.css` disables transitions/animations under `prefers-reduced-motion` and `.reduce-motion`, and workspace topbar provides an interactive `Motion auto` / `Motion off` toggle (`localStorage.getItem('marg-motion')`).
- **Mobile header fix**: Fixed the `390×844` overlap between `.marg-brand-float` and `.marg-nav-pill` (`22.38 px` overlap -> `25.34 px` verified clear gap after fix).
