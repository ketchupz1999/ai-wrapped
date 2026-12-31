# AI Wrapped · Personal AI Coding Year-in-Review Skill

Turn a full year of local AI coding logs (**Claude Code, Codex, Antigravity, Cursor, OpenCode, Hermes, Gemini CLI**) into:
1. A bespoke, interactive **3D single-file HTML report + `1440×3840` long poster**
2. **5 × `1080×1440` (3:4) social carousel cards** (Douyin / Xiaohongshu / X / WeChat Moments)
3. An **18-second `1080×1920` (9:16, 30fps) animated vertical MP4 reel** (Douyin / Reels / Shorts ready, with dark safe-zone framing & animated 3D city growth)

**100% locally computed, zero raw chat uploads, zero privacy leaks.**

**Live Interactive Demos / 在线示范站（同一份数据，5 套风格切换）**：
- **The Compute Gazette ·《2026 算力号外》（默认推荐，报刊版画风）**：https://ai2026.demo.goutuizi.top
- **Minimal 3D Islands ·《云上群岛》**：https://ai2026.demo.goutuizi.top/island/
- **High-Contrast Comic · 红黑漫画版**：https://ai2026.demo.goutuizi.top/p5/
- **Pixel Map · 像素年鉴版**：https://ai2026.demo.goutuizi.top/pixel/
- **Bright Illustration · 晴空插画版**：https://ai2026.demo.goutuizi.top/anime/

| The Compute Gazette · 报刊头版 (Default) | The Compute Gazette · 3D 算力版画城 |
| :---: | :---: |
| ![Gazette Cover Demo](assets/demo-gazette.webp) | ![Gazette 3D City Demo](assets/demo-gazette-city.webp) |
| **Minimal 3D Islands (《云上群岛》)** | **High-Contrast Comic (红黑漫画版)** |
| ![Monument Valley Edition Demo](assets/demo-island.webp) | ![High-Contrast Comic Demo](assets/demo-p5.webp) |

---

## Why This Skill? / 为什么做这个？

- **Deterministic Collection, Creative Presentation**：
  - **Data layer (`scripts/collect.py`)** is pure zero-dependency Python: handles `.jsonl.zst` compressed Codex logs, 5-tuple fork replay deduplication, Claude `message.id` deduplication, TokenTracker history backfill, multi-machine `--ssh` aggregation, and 24-hour circadian rhythm stats.
  - **Visual layer (`SKILL.md`)** locks the proven 5-act skeleton, 3D usability rules, Token-volume default ranking, and `1440×3840` poster spec, while letting your AI agent freely create **any visual style you want** (Retro Newspaper Gazette, Swiss Architectural Editorial, Industrial Minimal, Monument Valley 3D, High-Contrast Comic, Pixel Map, etc.).
- **Privacy First / 隐私优先**：
  - Outputs only anonymized numeric aggregates (`device_count`, daily/hourly counts, model totals). **Never saves hostnames, file paths, usernames, or conversation text.**
  - Built-in `scripts/privacy_check.py` scans the final HTML before you share it.

---

## Quick Start / 30 秒上手

### Option 1: One sentence to your AI Coding Agent (Easiest / 最省事)

Send this prompt to **Codex, Claude Code, Antigravity, OpenClaw, or Cursor**:

> Read `SKILL.md` from `https://github.com/ketchupz1999/ai-wrapped`, collect my 2026 AI usage locally with `scripts/collect.py`, verify privacy with `scripts/privacy_check.py`, and generate my personal 2026 AI Wrapped HTML + long poster + 5 social cards + 18s 9:16 vertical MP4 reel (`scripts/render_reel.py`) in **[Newspaper Gazette / Swiss Editorial / Minimal 3D / High-Contrast Comic]** style.

### Option 2: Install as a local Agent Skill

```bash
# For Codex
git clone https://github.com/ketchupz1999/ai-wrapped.git ~/.codex/skills/ai-wrapped

# For Claude Code
git clone https://github.com/ketchupz1999/ai-wrapped.git ~/.claude/skills/ai-wrapped

# For Antigravity / Gemini
git clone https://github.com/ketchupz1999/ai-wrapped.git ~/.gemini/skills/ai-wrapped
```

Then simply tell your agent: **"Run the `ai-wrapped` skill for my 2026 report in [your favorite style]."**

### Option 3: Run the Collector CLI Standalone

```bash
# Local machine only
python3 scripts/collect.py --year 2026 --out wrapped_data.json

# Aggregate across multiple SSH machines (hostnames are NOT written to output)
python3 scripts/collect.py --year 2026 --ssh home,dev-server --out wrapped_data.json

# Audit any generated HTML before publishing
python3 scripts/privacy_check.py my-wrapped.html --forbid "my-company,my-host"

# Render 5x 3:4 social cards + 18s 9:16 vertical animated MP4 reel (requires playwright + ffmpeg)
python3 scripts/render_reel.py --data wrapped_data.json --out ./social-pack
```

---

## Supported Tools / 支持的工具

| Tool | Local Log Sources | Deduplication |
|---|---|---|
| **Codex** | `~/.codex/sessions/**/*.jsonl` & `*.jsonl.zst`, `archived_sessions` | 5-tuple fork/resume replay dedup |
| **Claude Code** | `~/.claude/projects/**/*.jsonl` (+ TokenTracker backfill for cleaned logs) | `message.id` / `requestId` dedup |
| **Antigravity** | `~/.gemini/antigravity*/brain/*/.system_generated/logs/transcript_full.jsonl` | Exact per-turn tokens |
| **Gemini CLI** | `~/.gemini/tmp/*/chats/*.json` | Exact per-message tokens |
| **Hermes** | `~/.hermes/**/state.db` (active profiles) | Cross-profile row dedup |
| **OpenCode** | `~/.local/share/opencode/opencode.db` | Exact assistant messages |
| **Cursor** | `~/.tokentracker/tracker/queue.jsonl` (if installed) | Half-hour snapshot dedup |

---

## Repository Structure

```text
ai-wrapped/
├── SKILL.md                  # Agent Skill instructions (fixed 5-act skeleton + creative rules)
├── scripts/
│   ├── collect.py            # Zero-dependency Python collector (local + optional --ssh)
│   ├── render_reel.py        # 5x 3:4 social cards + 18s 9:16 vertical animated MP4 reel renderer
│   └── privacy_check.py      # Pre-share privacy & external-CDN scanner
├── assets/                   # Anonymized demo screenshots
├── README.md
└── LICENSE                   # MIT
```

## License

MIT
