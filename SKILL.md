---
name: ai-wrapped
description: "Collect local (and optional SSH multi-device) AI coding tool token usage locally with strict deduplication & privacy anonymization, then generate a bespoke, interactive 3D single-file HTML AI Wrapped report + 1440x3840 shareable long-scroll PNG poster in any visual style."
---

# ai-wrapped — Personal AI Year-in-Review Skill

Generate a stunning, shareable, 100% locally computed **AI Wrapped** interactive web page and ultra-high-res `1440×3840` long poster from your real AI coding logs — without uploading raw chat logs anywhere.

## Design Philosophy (Fixed Skeleton + Creative Freedom)

- **Deterministic Data Layer**: Always collect and deduplicate numbers with `scripts/collect.py` (never invent numbers). Use AI reasoning only to help locate non-standard backups, custom profiles, or missing model prices if the user says numbers look low.
- **Creative Presentation Layer**: Keep the proven 5-act structure and quality gates fixed, while giving the AI full freedom on **visual theme, custom opening artwork, brand mascots/emblems, 3D architecture aesthetic, and personality-rich copywriting** tailored to the user's actual circadian rhythm and peak nights.

---

## Step 1: Collect & Verify Local Data (Privacy-First)

Run the zero-dependency Python collector locally (supports Claude Code, Codex incl. `.jsonl.zst`, Antigravity, Gemini CLI, OpenCode, Hermes, and TokenTracker/Cursor history):

```bash
python3 scripts/collect.py --year 2026 --out wrapped_data.json
```

Optional flags:
- `--ssh host1,host2` — stream-collect across multiple SSH machines and merge into one anonymized report (outputs only `device_count`, never hostnames or paths).
- `--extra-backup /path/to/backup.tar.zst` — stream-parse archived Codex/Claude `.tar.zst` backups without extracting to disk.

### Audit & Fallback Rules (when numbers look incomplete)
If the user suspects missing months or tools:
1. Check for compressed `.jsonl.zst` Codex logs, `~/.claude/stats-cache.json` (note: Claude's `stats-cache` may double-count streaming chunks ~1.9×; prefer raw logs or TokenTracker queues over `stats-cache`), extra Hermes profiles, or archive zips.
2. Never double-count local proxy gateways (e.g., LiteLLM / CPA) alongside client logs.
3. Confirm key totals (`total_tokens`, `total_cost_usd`, `active_days`, `peak_day`, `avg_start`/`avg_end`) with the user before rendering.

---

## Step 2: Align Style in 10 Seconds

Ask the user (or accept directly if already stated):
1. **Visual style keywords** (2–3 words, e.g., *Retro Newspaper Gazette / Pen-and-Ink Engraving*, *Swiss Architectural Editorial*, *Braun Industrial Minimal*, *Monument Valley 3D*, *High-Contrast Comic*, *Pixel Map*). Match the user's personality and tone — default to crisp, understated editorial copy rather than overly cute titles unless the user specifically asks for a cute/anime style.
2. **Avoid list** (optional, e.g., *no sci-fi tech vibe*, *no dark mode*).
3. **Default poster signature** (custom nickname/handle, defaults to an anonymous traveler name).

---

## Step 3: Generate the 5-Act Single-File HTML + Long Poster

Output a **single self-contained HTML file** (zero external CDNs, works 100% offline, responsive on desktop `1280×720` / `1440×900` and mobile `390×844`):

### Fixed 5-Act Information Architecture
1. **Act 1 · Opening Impact**:
   - Bespoke theme artwork (if image generation is available, generate & embed an original hero illustration; otherwise craft rich bespoke SVG/Canvas art).
   - Giant `Total Tokens` + `Equivalent API Value (USD)` + 4 core metrics (`Active Days`, `Cache Hit %`, `N Devices`, `Total Turns`).
   - Top header with quick jumps: `Jump to 3D Stage` & `Generate Long Poster`.
2. **Act 2 · Frontier Model Roster (Top 8)**:
   - **Default sort by Token volume descending**, with a clean toggle to switch to Equivalent USD sorting.
   - Give each model family a distinct, theme-matched emblem (e.g., crab/starburst for Claude, rosette for OpenAI, twin-star compass for Gemini).
   - Display real **Tokens, Equivalent USD, First–Last Active Dates, and Active Days** per model, plus a seasonal progression timeline.
3. **Act 3 · Deep Circadian Rhythm & Real-World Scale**:
   - 24-hour activity chart highlighting `avg_start`, `peak_hour`, `avg_end`, `late_night_days` (00:00–05:00), `latest_stay_up`, `longest_streak`, and `Top 5 Busiest Days`.
   - Interactive real-world scale visualizer (default: **A4 paper stack height vs Mount Everest 8.85 km**, toggleable with classic book equivalents) + 6 unlocked achievement badges.
4. **Act 4 · Interactive 3D Monument / City Stage (Zero Clutter)**:
   - 365 days rendered as a **true 3D volumetric architectural scene** (clear lit/shaded faces, cast shadows, dramatic height tiers across 5 levels, distinct peak monument with particles/glow).
   - **Strict usability rules**:
     - Lock pitch angle (`25°–82°`, never flip underground).
     - 4 smooth preset cameras: `45° Isometric`, `Top-Down 12-Month Calendar (zero occlusion)`, `Side Skyline`, `Peak Day Close-up`.
     - **No `<select>` dropdowns**: use multi-select pill buttons for Tools, `1–12` month jump buttons, `Token / $ USD` toggle, `Theme Palette / Color by Tool` toggle, and `Fullscreen` toggle.
     - Auto-play `2×` tour on scroll into view (with `1× / 2× / 4×` speed controls, pause/resume, and drag-to-take-over timeline slider).
     - Top bar must **never overlap** titles or controls at `1280×720`, and the bottom 365-day slider must stay visible inside `1280×720`.
5. **Act 5 · Ultra-High-Res Shareable Long Poster (`1440×3840` PNG)**:
   - Large scrollable in-page preview + editable signature input + one-click PNG download.
   - Must pack the complete story into one scroll-worthy graphic: opening art & totals, 12-month bar chart + 365-day heatmap, Top 4 tools, Top 8 models with dates & USD, 24-hour rhythm + late-night records + busiest days, real-world A4/Everest scale, badges, and signature stamp.

---

## Step 4: Mandatory Privacy & Visual Quality Gate

Before delivering the HTML to the user, **always** run:

1. **Privacy leak scan** (must exit `0`):
   ```bash
   python3 scripts/privacy_check.py <output.html> --forbid "<any custom sensitive words>"
   ```
   Verify **zero** machine/host names, local file paths, IP addresses, emails, usernames, or external CDN URLs.
2. **Syntax & Headless Browser Visual Inspection**:
   - Validate JS syntax with `node` and confirm zero console errors in headless Chrome.
   - Capture & visually inspect screenshots at **`1280×720`** (all 5 acts + 3D tool-color/top-down/skyline views), **`390×844`** mobile, and the exported **`1440×3840` PNG** thumbnail. Fix any overlap, clipping, or unreadable text before delivery.

---

## Step 5: Generate 3:4 Social Carousel Cards & 9:16 Animated Vertical Reel (Douyin / Reels / Shorts)

Long posters (`1440×3840`) get cropped on vertical video platforms (Douyin / TikTok / Reels / Shorts). Offer or run the built-in deterministic renderer directly on `wrapped_data.json`:

```bash
# Generates 5x 1080x1440 (3:4) PNG cards + 18s 1080x1920 (9:16, 30fps) animated MP4 reel (~15 seconds)
python3 scripts/render_reel.py --data wrapped_data.json --out ./social-pack
```

Optional flags:
- `--hero /path/to/custom-hero.webp` — embed a custom AI-generated cover illustration (otherwise uses the built-in architectural engraving SVG).
- `--site-url "example.com"` — display your interactive demo link on Card 5 & the closing video frame.
- `--cards-only` — output only the 5 `3:4` carousel PNGs if `ffmpeg` is not installed.

**Customizing the video style**: `scripts/render_reel.py` renders frames deterministically via HTML5 Canvas + `ffmpeg` stdin pipe with **dark safe-zone top/bottom bands** (so white mobile platform UI never overlaps the content). If the user wants the 9:16 reel in another visual theme (e.g., Monument Valley, Swiss Minimal, High-Contrast Comic), adapt the canvas beat functions in `scripts/render_reel.py` while keeping the `1080×1920` safe zones and 5-beat pacing.
