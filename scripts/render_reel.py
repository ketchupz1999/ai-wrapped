#!/usr/bin/env python3
"""
AI Wrapped Social Pack & 9:16 Vertical Reel Renderer (The Compute Gazette style)

Reads anonymized `wrapped_data.json` produced by `scripts/collect.py` and outputs:
  1. Five 1080x1440 (3:4) high-res social carousel PNGs (Douyin / Xiaohongshu / X / Moments)
  2. One 18-second 1080x1920 (9:16, 30fps) Douyin / Reels / Shorts animated MP4 video
     with dark safe-zone bands so platform white UI never obscures the newspaper layout.

Dependencies:
  - Python 3.9+
  - playwright (`pip install playwright && playwright install chromium`)
  - ffmpeg (`brew install ffmpeg` / `apt install ffmpeg`, optional with --cards-only)
"""
import argparse
import base64
import json
import pathlib
import shutil
import subprocess
import sys

# Default QR pointing to https://github.com/ketchupz1999/ai-wrapped
DEFAULT_QR_URI = (
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAUoAAAFKCAIAAAD0S4FSAAAGNElEQVR4nO3dsY0kNxBA"
    "UZ2gCOQpA+UfjTKQpxRG7lkE7ngEi3/fcxfT09PbH3QK5LfP5/MbUPT77RsATpE3ZMkbsuQNWfKGLHlDlrwhS96QJW/I"
    "kjdkyRuy5A1Z8oYseUOWvCFL3pAlb8iSN2TJG7L+2Pnwn3/9/avuY4j//v1n8ded37tz5XOf3XHuaez4au/kmtUbsuQN"
    "WfKGLHlDlrwhS96QJW/IkjdkyRuytqbW1s5NJu24NXm2c+Vber9o5l2dm7SzekOWvCFL3pAlb8iSN2TJG7LkDVnyhix5"
    "Q9bBqbW1c5M6L+7jdevK62d1bkrv1v5way++k2tWb8iSN2TJG7LkDVnyhix5Q5a8IUvekCVvyLo2tfaindmjc2eAnnNr"
    "Lm3mTNuLrN6QJW/IkjdkyRuy5A1Z8oYseUOWvCFL3pBlau2XubVT18wdwnqni77I6g1Z8oYseUOWvCFL3pAlb8iSN2TJ"
    "G7LkDVnXptZenEy6tQfYi997a1+6HS++k2tWb8iSN2TJG7LkDVnyhix5Q5a8IUvekCVvyDo4tXbrXMuZXpw8e/F7177a"
    "O2n1hix5Q5a8IUvekCVvyJI3ZMkbsuQNWfKGrK2ptd7eVGtf7ffuuPWs/I++Z/WGLHlDlrwhS96QJW/IkjdkyRuy5A1Z"
    "8oasram1nf20Zu4BtvbiRNTMe76159m5t25mC1ZvyJI3ZMkbsuQNWfKGLHlDlrwhS96QJW/IGrrX2rmppp35oXNuTVOt"
    "3freW1feMfO9snpDlrwhS96QJW/IkjdkyRuy5A1Z8oYseUPW1tTa2sxdzXbuame27NxU04uTdjOn9HqzklZvyJI3ZMkb"
    "suQNWfKGLHlDlrwhS96QJW/I+vb5fH76w+fm0l6ceHtxR7Rzbr0b/gvfs3pDlrwhS96QJW/IkjdkyRuy5A1Z8oYseUPW"
    "wb3WerNHt37RrYmoc3vLnfveFyfPzr05Vm/IkjdkyRuy5A1Z8oYseUOWvCFL3pAlb8g6OLW249a81Nqt00VvTXHtuPW9"
    "M916GlZvyJI3ZMkbsuQNWfKGLHlDlrwhS96QJW/I2johdMfMvdbWZt7VObfm4WbO4b148qzVG7LkDVnyhix5Q5a8IUve"
    "kCVvyJI3ZMkbsram1mae5DhzV7NbJ2bOdOu/v3PlF1m9IUvekCVvyJI3ZMkbsuQNWfKGLHlDlrwh6+Bea725tHNuzVrN"
    "nPGauVveOfZaA36YvCFL3pAlb8iSN2TJG7LkDVnyhix5Q9Yf5y49c0LoxVmrmWbOlq3v6sVzaXdYvSFL3pAlb8iSN2TJ"
    "G7LkDVnyhix5Q5a8IWtrau3W3FJvumjm+aEvPucXd54796ys3pAlb8iSN2TJG7LkDVnyhix5Q5a8IUvekHXwhNC1mVNN"
    "L+7FtfOLzn3vjlsnwM48PXaH1Ruy5A1Z8oYseUOWvCFL3pAlb8iSN2TJG7K2pta+2kTUuSvf2uVrbeb02Ewz5+Gs3pAl"
    "b8iSN2TJG7LkDVnyhix5Q5a8IUvekLV1QuiLu0/N3C9tbeZc2i23nsbOZ2/NtFm9IUvekCVvyJI3ZMkbsuQNWfKGLHlD"
    "lrwha2tq7cU9sdZ2JoRuzXjdmjyb+d8/9zRmzvCtWb0hS96QJW/IkjdkyRuy5A1Z8oYseUOWvCFra2ptbeaUz8yzONdm"
    "TmLt7B/24tmyL7J6Q5a8IUvekCVvyJI3ZMkbsuQNWfKGLHlD1sGptTVzS9+7NQH24rO6tcfbzDNA16zekCVvyJI3ZMkb"
    "suQNWfKGLHlDlrwhS96QdW1qrefWZNLauWmqmSeE7jznnV80c6bN6g1Z8oYseUOWvCFL3pAlb8iSN2TJG7LkDVmm1n7A"
    "uemimRNg57z4rF68Z6s3ZMkbsuQNWfKGLHlDlrwhS96QJW/Ikjdkfft8Pj/94Zm7i63duucXn9WOmXuPfbVzaa3ekCVv"
    "yJI3ZMkbsuQNWfKGLHlDlrwhS96QdXCvtd7+YSbeXjfzzFMnhAI/TN6QJW/IkjdkyRuy5A1Z8oYseUOWvCFra681YDKr"
    "N2TJG7LkDVnyhix5Q5a8IUvekCVvyJI3ZMkbsuQNWfKGLHlDlrwhS96QJW/IkjdkyRuy5A1Z/wMnHg+7D7/UvgAAAABJ"
    "RU5ErkJggg=="
)

# Built-in steel-engraving Night Desk fallback SVG (used when --hero is not provided)
FALLBACK_HERO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 490">
  <rect width="860" height="490" fill="#f6efdf"/>
  <g stroke="#23201c" fill="none" stroke-linecap="round" stroke-linejoin="round">
    <rect x="42" y="28" width="776" height="434" stroke-width="2.2"/>
    <line x1="42" y1="296" x2="818" y2="296" stroke-width="2"/>
    <line x1="210" y1="28" x2="210" y2="296" stroke-width="2.5"/>
    <line x1="430" y1="28" x2="430" y2="296" stroke-width="2.5"/>
    <line x1="650" y1="28" x2="650" y2="296" stroke-width="2.5"/>
    <!-- Vermilion sun -->
    <circle cx="570" cy="112" r="28" fill="#B91C1C" stroke="none"/>
    <!-- City skyline outside window -->
    <g fill="#e9e1cf" stroke-width="1.3">
      <rect x="66" y="185" width="44" height="111"/>
      <rect x="116" y="142" width="52" height="154"/>
      <rect x="174" y="205" width="32" height="91"/>
      <rect x="224" y="168" width="56" height="128"/>
      <rect x="288" y="120" width="48" height="176"/>
      <rect x="344" y="190" width="76" height="106"/>
      <rect x="444" y="150" width="54" height="146"/>
      <rect x="506" y="86" width="42" height="210"/>
      <line x1="527" y1="54" x2="527" y2="86" stroke-width="2"/>
      <rect x="556" y="165" width="64" height="131"/>
      <rect x="666" y="138" width="58" height="158"/>
      <rect x="732" y="194" width="66" height="102"/>
    </g>
    <!-- Hatching on buildings -->
    <g stroke="#23201c" stroke-width=".7" opacity=".55">
      <path d="M124 156h36M124 170h36M124 184h36M124 198h36M124 212h36M124 226h36M124 240h36M124 254h36"/>
      <path d="M296 134h32M296 148h32M296 162h32M296 176h32M296 190h32M296 204h32M296 218h32M296 232h32"/>
      <path d="M514 102h26M514 116h26M514 130h26M514 144h26M514 158h26M514 172h26M514 186h26M514 200h26M514 214h26"/>
      <path d="M674 154h42M674 170h42M674 186h42M674 202h42M674 218h42M674 234h42"/>
    </g>
    <!-- Perspective desk -->
    <polygon points="90,462 190,320 670,320 770,462" fill="#efe7d4" stroke-width="2.2"/>
    <line x1="160" y1="362" x2="700" y2="362" stroke-width="1" stroke-dasharray="4 4"/>
    <!-- Dual monitors -->
    <rect x="260" y="240" width="150" height="92" fill="#f6efdf" stroke-width="2.2"/>
    <rect x="270" y="250" width="130" height="72" fill="#23201c"/>
    <path d="M282 266h72M282 278h104M282 290h56M282 302h88" stroke="#f6efdf" stroke-width="1.6"/>
    <line x1="335" y1="332" x2="335" y2="352" stroke-width="3"/>
    <line x1="305" y1="352" x2="365" y2="352" stroke-width="2.5"/>
    <rect x="442" y="240" width="150" height="92" fill="#f6efdf" stroke-width="2.2"/>
    <rect x="452" y="250" width="130" height="72" fill="#23201c"/>
    <path d="M464 266h96M464 278h64M464 290h100M464 302h48" stroke="#f6efdf" stroke-width="1.6"/>
    <path d="M532 290h38" stroke="#B91C1C" stroke-width="2.2"/>
    <line x1="517" y1="332" x2="517" y2="352" stroke-width="3"/>
    <line x1="487" y1="352" x2="547" y2="352" stroke-width="2.5"/>
    <!-- Desk lamp -->
    <path d="M180 356 L152 288 L206 250" stroke-width="2.5"/>
    <polygon points="196,242 232,260 218,274 188,256" fill="#23201c"/>
    <ellipse cx="180" cy="358" rx="22" ry="6" fill="#23201c"/>
    <!-- Keyboard & coffee mug -->
    <polygon points="315,382 545,382 558,414 302,414" fill="#f6efdf" stroke-width="1.8"/>
    <path d="M322 392h216M316 402h228" stroke-width="1"/>
    <rect x="612" y="366" width="28" height="32" rx="3" fill="#f6efdf" stroke-width="1.8"/>
    <path d="M640 374c10 0 10 16 0 16" stroke-width="1.8"/>
    <path d="M620 358c0-8 6-8 6-15M630 358c0-8 6-8 6-15" stroke-width="1.1"/>
  </g>
</svg>"""


def load_image_uri(path_str: str) -> str:
    p = pathlib.Path(path_str)
    raw = p.read_bytes()
    ext = p.suffix.lower().lstrip(".")
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp", "svg": "image/svg+xml"}.get(ext, "image/png")
    return f"data:{mime};base64," + base64.b64encode(raw).decode("ascii")


def normalize_data(raw: dict) -> dict:
    """Normalize `scripts/collect.py` ai-wrapped-v1 JSON into render-ready payload."""
    year = int(raw.get("year", 2026))
    days_raw = raw.get("days", [])
    days = []
    for item in days_raw:
        if isinstance(item, dict):
            iso = str(item.get("d", ""))
            mmdd = iso[5:] if len(iso) >= 10 else iso
            days.append([mmdd, int(item.get("t", 0)), float(item.get("c", 0.0)), int(item.get("n", 0))])
        elif isinstance(item, list) and len(item) >= 4:
            days.append([str(item[0]), int(item[1]), float(item[2]), int(item[3])])

    # Models sorted by Token volume descending (Top 8)
    models_raw = raw.get("models", [])
    models = []
    if isinstance(models_raw, list):
        for m in models_raw:
            models.append({
                "name": str(m.get("name", "Unknown")),
                "tokens": int(m.get("tokens", 0)),
                "cost": float(m.get("cost", 0.0)),
                "first": str(m.get("first") or f"{year}-01-01"),
                "last": str(m.get("last") or f"{year}-12-31"),
                "active_days": int(m.get("active_days", 0)),
            })
    elif isinstance(raw.get("model_timeline"), dict):
        for name, m in raw["model_timeline"].items():
            models.append({
                "name": name,
                "tokens": int(m.get("tokens", 0)),
                "cost": float(m.get("cost", 0.0)),
                "first": str(m.get("first") or f"{year}-01-01"),
                "last": str(m.get("last") or f"{year}-12-31"),
                "active_days": int(m.get("active_days", 0)),
            })
    models.sort(key=lambda x: (-x["tokens"], -x["cost"]))
    models = models[:8]

    rhythm = raw.get("rhythm", {})
    hourly = rhythm.get("hourly_calls") or raw.get("hourly_calls") or [0] * 24
    if len(hourly) < 24:
        hourly = list(hourly) + [0] * (24 - len(hourly))

    streak_obj = rhythm.get("longest_streak") or raw.get("longest_streak") or {"days": 0, "end": ""}
    latest_list = rhythm.get("latest_stay_up") or []
    latest_str = "00:00"
    latest_day = ""
    if latest_list and isinstance(latest_list[0], dict):
        latest_str = str(latest_list[0].get("latest_time", "00:00"))
        latest_day = str(latest_list[0].get("day", ""))[5:]
    elif isinstance(raw.get("late"), list) and raw["late"]:
        latest_day, latest_str = str(raw["late"][0][0]), str(raw["late"][0][1])

    peak_idx = 0
    for idx, d in enumerate(days):
        if d[1] > (days[peak_idx][1] if days else -1):
            peak_idx = idx

    total_tokens = int(raw.get("total_tokens", sum(d[1] for d in days)))
    total_cost = float(raw.get("total_cost_usd", raw.get("total_cost", sum(d[2] for d in days))))
    total_calls = int(raw.get("total_calls", sum(d[3] for d in days)))
    active_days = int(raw.get("active_days", sum(1 for d in days if d[1] > 0)))

    return {
        "year": year,
        "device_count": int(raw.get("device_count", 1)),
        "total_tokens": total_tokens,
        "total_cost": total_cost,
        "total_calls": total_calls,
        "active_days": active_days,
        "cache_hit_pct": float(raw.get("cache_hit_pct", 0.0)),
        "models": models,
        "hourly_calls": [int(x) for x in hourly[:24]],
        "peak_hour": int(rhythm.get("peak_hour", raw.get("peak_hour", max(range(24), key=lambda h: hourly[h]) if any(hourly) else 15))),
        "avg_start": str(rhythm.get("avg_start", raw.get("avg_start", "10:00"))),
        "avg_end": str(rhythm.get("avg_end", raw.get("avg_end", "23:30"))),
        "late_night_days": int(rhythm.get("late_night_days", raw.get("late_night_days_count", 0))),
        "longest_streak": {"days": int(streak_obj.get("days", 0)), "end": str(streak_obj.get("end", ""))},
        "latest_time": latest_str,
        "latest_day": latest_day,
        "peak_idx": peak_idx,
        "days": days,
    }


def build_htmls(payload: dict, hero_uri: str, qr_uri: str, repo_url: str, site_url: str, title: str):
    data_js = json.dumps(payload, ensure_ascii=False)
    repo_js = json.dumps(repo_url, ensure_ascii=False)
    site_js = json.dumps(site_url, ensure_ascii=False)
    title_js = json.dumps(title, ensure_ascii=False)

    # Shared JS helpers for both cards & video
    shared_js = f"""
const D = {data_js};
const REPO_URL = {repo_js};
const SITE_URL = {site_js};
const PAPER_TITLE = {title_js};
const ink='#23201c', red='#B91C1C', blue='#1E3A5F', paper='#f6efdf', muted='#686252', line='#938976', darkBg='#1c1a17';
const many=(n,f)=>Array.from({{length:n}},(_,i)=>f(i)).join('');
const pad=i=>String(i).padStart(2,'0');
function fmtTok(n) {{
  if (n >= 1e9) return (n/1e9).toFixed(2) + 'B';
  if (n >= 1e6) return (n/1e6).toFixed(1) + 'M';
  if (n >= 1e3) return (n/1e3).toFixed(1) + 'K';
  return String(n);
}}
function fmtTokParts(n) {{
  if (n >= 1e9) return [(n/1e9).toFixed(2)+'B', 'TOKENS'];
  if (n >= 1e6) return [(n/1e6).toFixed(1)+'M', 'TOKENS'];
  return [n.toLocaleString('en-US'), 'TOKENS'];
}}
function fmtCalls(n) {{
  if (n >= 1e6) return (n/1e6).toFixed(1)+'M';
  if (n >= 1e3) return (n/1e3).toFixed(1)+'K';
  return String(n);
}}
const usd = n => '$' + n.toLocaleString('en-US', {{minimumFractionDigits:2, maximumFractionDigits:2}});
const usdInt = n => '$' + Math.round(n).toLocaleString('en-US');
const cnyWan = n => {{
  const cny = n * 7.2;
  return cny >= 10000 ? '≈ ¥' + (cny/10000).toFixed(1) + ' 万' : '≈ ¥' + Math.round(cny).toLocaleString('en-US');
}};
const days = D.days;
const peakIdx = Math.min(D.peak_idx || 0, Math.max(0, days.length - 1));
const peakDay = days[peakIdx] || ['01-01', 0, 0, 0];
const busy = [...days].filter(d => d[1] > 0).sort((a,b) => b[1] - a[1]).slice(0, 5);
const models = D.models || [];
// Real-world A4 paper calculation: 500 tokens/sheet, 0.1 mm/sheet
const sheets = D.total_tokens / 500;
const paperMeters = sheets * 0.0001;
const paperKm = paperMeters / 1000;
const peakDayMeters = (peakDay[1] / 500) * 0.0001;
const useEverest = paperKm >= 1.5;
const refName = useEverest ? '珠峰' : '东方明珠';
const refMeters = useEverest ? 8850 : 468;
const refLabel = useEverest ? '8.85 km' : '468 m';
const paperLabel = paperKm >= 1 ? paperKm.toFixed(1) + ' km' : Math.round(paperMeters) + ' m';
const paperTitle = paperKm >= 1 ? paperKm.toFixed(1) + ' 公里' : Math.round(paperMeters).toLocaleString('en-US') + ' 米';
const paperRatio = (paperMeters / refMeters).toFixed(2);
const sheetsLabel = sheets >= 1e8 ? (sheets/1e8).toFixed(2)+' 亿张' : (sheets >= 1e4 ? Math.round(sheets/1e4).toLocaleString('en-US')+' 万张' : Math.round(sheets).toLocaleString('en-US')+' 张');

const icon=s=>'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none" stroke="'+ink+'" stroke-linejoin="round" stroke-width="1.65">'+s+'</svg>';
const circle=r=>'<circle cx="32" cy="32" r="'+r+'"/>';
const path=d=>'<path d="'+d+'"/>';
const rotate=(n,s)=>many(n,i=>'<g transform="rotate('+360*i/n+' 32 32)">'+s+'</g>');
const crab=icon(path('M13 28Q32 14 51 28L47 39Q32 52 17 39Z')+['','translate(64 0) scale(-1 1)'].map(tr=>'<g transform="'+tr+'">'+path('M16 31Q3 28 4 16L10 8L9 18L18 11Q20 21 11 23L19 26M7 14L8 21L14 18M17 29Q24 22 31 25')+many(4,i=>path('M'+(15+i*2)+' '+(31+i*4)+'l-11 '+(1+i)+'l'+(-3+i*2)+' '+(9-i)+'l'+(6-i*2)+' -6Z'))+'</g>').join('')+many(9,i=>path('M'+(20+i*3)+' 29l-3 6 5 4'))+path('M25 42H39M22 20L25 23M42 20L39 23'));
const knot=icon(circle(29)+circle(26)+rotate(6,path('M32 32L20 16Q33 -1 44 16L32 32ZM32 26L24 16Q32 6 40 16ZM32 22L28 16L32 12L36 16Z'))+circle(8));
const star=icon(circle(26)+circle(23)+rotate(24,path('M32 3V8'))+'<ellipse cx="32" cy="32" rx="31" ry="11" transform="rotate(-32 32 32)"/>'+path('M26 10Q28 31 47 33Q28 35 26 54Q24 35 6 33Q24 30 26 10ZM43 8Q44 19 55 20Q44 21 43 32Q42 21 31 20Q42 19 43 8Z')+path('M26 21V45L32 33H17M43 14V26L47 20H38'));
const emblem=n=>/claude|opus|sonnet|haiku/i.test(n)?crab:/gpt|o1|o3|o4|codex/i.test(n)?knot:star;
const awards=[
  ['勤务记录', String(D.active_days), '活跃天'],
  ['夜班记录', String(D.late_night_days), '个凌晨'],
  ['连续出勤', String(D.longest_streak.days), '天连用'],
  ['单日峰值', fmtTok(peakDay[1]), peakDay[0].replace('-',' · ')],
  ['末班记录', D.latest_time || D.avg_end, D.latest_day ? D.latest_day+' 最晚' : '平均收工'],
  ['缓存复用', D.cache_hit_pct.toFixed(1)+'%', '命中率']
];
function sealSvg([a,b,c],j){{
  const col = j%2 ? blue : red;
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" fill="none" stroke="'+col+'"><g transform="translate(28 28)">'+(j%2?'<rect x="-21" y="-17" width="106" height="98" rx="10" stroke-width="3"/><rect x="-17" y="-13" width="98" height="90" rx="7"/>':circle(55)+circle(52)+circle(49)+rotate(64,path('M32 -23v3')))+path('M-10 15H74M-10 49H74M-8 12H72M-8 52H72')+'</g><g fill="'+col+'" stroke="none" text-anchor="middle" font-family="Times New Roman,Songti SC,serif" font-weight="bold"><text x="60" y="34" font-size="14">'+a+'</text><text x="60" y="69" font-size="'+(b.length>5?22:28)+'">'+b+'</text><text x="60" y="97" font-size="14">'+c+'</text></g></svg>';
}}
"""

    cards_html = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><style>
:root {{
  --p:#f6efdf; --i:#23201c; --r:#B91C1C; --b:#1E3A5F; --g:#686252; --line:#938976;
  --ser:"Times New Roman","Songti SC","STSong","Noto Serif CJK SC",serif;
  --sans:"PingFang SC","Helvetica Neue",sans-serif;
}}
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ background:#1a1917; font-family:var(--sans); color:var(--i); font-variant-numeric:tabular-nums; }}
.card {{
  width:1080px; height:1440px; background:var(--p); position:relative; overflow:hidden;
  padding:52px 58px 46px; display:flex; flex-direction:column; justify-content:space-between;
}}
.card::after {{
  content:""; position:absolute; inset:0; pointer-events:none; z-index:2; opacity:.14; mix-blend-mode:multiply;
  background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='175' height='175'%3E%3Cfilter id='a'%3E%3CfeTurbulence baseFrequency='.71' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Cpath fill='%23888' filter='url(%23a)' d='M0 0h175v175H0z'/%3E%3C/svg%3E");
}}
.red{{color:var(--r)}} .blue{{color:var(--b)}}
.top-meta{{display:flex;justify-content:space-between;align-items:center;font:700 20px var(--ser);letter-spacing:.1em;padding-bottom:14px;border-bottom:2px solid var(--i)}}
.mast-title{{font:700 74px/1.02 var(--ser);letter-spacing:-.04em;text-align:center;padding:18px 0 14px;border-bottom:5px double var(--i)}}
.sub-strip{{display:flex;justify-content:space-between;align-items:center;font:600 18px var(--ser);letter-spacing:.08em;color:var(--g);padding:10px 0;border-bottom:1px solid var(--i)}}
.sec-head{{display:flex;justify-content:space-between;align-items:flex-end;padding-bottom:18px;border-bottom:4px double var(--i)}}
.sec-left{{display:flex;align-items:center;gap:20px}}
.sec-num{{font:italic 700 66px/1 var(--ser);color:var(--r);border-right:2px solid var(--line);padding-right:20px}}
.sec-caps{{font:700 16px var(--ser);letter-spacing:.16em;color:var(--b);margin-bottom:4px}}
.sec-h2{{font:700 48px/1.1 var(--ser)}}
.sec-tag{{font:700 18px var(--ser);letter-spacing:.12em;color:var(--g)}}
.foot{{display:flex;justify-content:space-between;align-items:center;padding-top:16px;border-top:2px solid var(--i);font:600 20px var(--ser);letter-spacing:.06em;color:var(--g)}}
.foot b{{color:var(--i)}} .foot .next{{color:var(--r);font-weight:700}}
.c1-numbers{{padding:24px 0 10px}}
.eyebrow{{font:700 20px var(--ser);letter-spacing:.16em;color:var(--r);display:flex;align-items:center;gap:12px}}
.eyebrow::before{{content:"";width:34px;height:3px;background:var(--r);display:inline-block}}
.giant{{font:700 152px/.95 var(--ser);letter-spacing:-.055em;margin-top:10px}}
.giant span{{font-size:32px;letter-spacing:.06em;margin-left:14px;color:var(--g)}}
.money-row{{display:flex;align-items:baseline;gap:18px;margin-top:14px;font-family:var(--ser)}}
.money-row .usd{{font:700 64px/1 var(--ser);color:var(--r)}}
.money-row .cny{{font:700 36px/1 var(--ser);color:var(--i)}}
.money-row .hint{{font:500 19px var(--sans);color:var(--g)}}
.c1-art{{margin:14px 0 8px;text-align:center;border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:16px 0 12px}}
.c1-art img{{width:860px;height:470px;object-fit:contain;mix-blend-mode:multiply;display:block;margin:0 auto}}
.c1-art .cap{{font:italic 18px var(--ser);color:var(--g);margin-top:6px;letter-spacing:.06em}}
.c1-lead{{font:700 28px/1.62 var(--ser);padding:10px 0 6px}}
.c1-facts{{display:grid;grid-template-columns:repeat(4,1fr);border-top:4px double var(--i);padding-top:18px}}
.c1-fact{{text-align:center;padding:0 8px}} .c1-fact+.c1-fact{{border-left:1px solid var(--line)}}
.c1-fact strong{{display:block;font:700 44px/1.05 var(--ser);letter-spacing:-.03em}}
.c1-fact strong small{{font-size:22px;font-weight:600}}
.c1-fact span{{display:block;font:600 18px var(--sans);color:var(--b);margin-top:6px;letter-spacing:.06em}}
.m-head{{display:grid;grid-template-columns:56px 1fr 220px 190px;font:700 18px var(--sans);color:var(--g);padding:16px 0 10px;border-bottom:2px solid var(--i)}}
.m-head span:nth-child(3),.m-head span:nth-child(4){{text-align:right}}
.m-row{{display:grid;grid-template-columns:56px 1fr 220px 190px;align-items:center;padding:17px 0;border-bottom:1px solid #aba18e}}
.m-row.top1{{background:rgba(185,28,28,0.055);margin:0 -16px;padding:20px 16px;border-bottom:2px solid var(--r)}}
.m-rank{{font:italic 700 32px var(--ser);color:var(--g)}} .m-row.top1 .m-rank{{color:var(--r)}}
.m-name-col{{display:flex;align-items:center;gap:16px}} .m-name-col svg{{width:48px;height:48px;flex-shrink:0}}
.m-name{{font:700 28px/1.15 var(--ser)}} .m-row.top1 .m-name{{color:var(--r)}}
.m-dates{{font:500 18px var(--ser);color:var(--g);margin-top:4px}}
.m-tok-col{{text-align:right}} .m-tok{{font:700 32px/1.1 var(--ser);color:var(--b)}} .m-row.top1 .m-tok{{color:var(--r)}}
.m-bar-wrap{{height:10px;background:#ded6c6;margin-top:8px;overflow:hidden}}
.m-bar{{height:100%;background:repeating-linear-gradient(-55deg,var(--b) 0 3px,transparent 3px 5px)}}
.m-row.top1 .m-bar{{background:repeating-linear-gradient(-55deg,var(--r) 0 3px,transparent 3px 5px)}}
.m-cost-col{{text-align:right}} .m-usd{{font:700 26px var(--ser)}} .m-days{{font:500 17px var(--sans);color:var(--g);margin-top:4px}}
.m-note-box{{border:1.5px solid var(--i);background:rgba(255,252,244,0.65);padding:20px 24px;margin-top:14px}}
.m-note-box .k{{font:700 16px var(--ser);letter-spacing:.14em;color:var(--r);margin-bottom:6px}}
.m-note-box p{{font:600 23px/1.55 var(--ser)}}
.n-stats{{display:grid;grid-template-columns:repeat(5,1fr);padding:22px 0 18px;border-bottom:1px solid var(--line)}}
.n-stat{{text-align:center}} .n-stat+.n-stat{{border-left:1px solid var(--line)}}
.n-stat label{{display:block;font:600 18px var(--sans);color:var(--g);margin-bottom:6px}}
.n-stat strong{{font:700 40px/1 var(--ser)}}
.n-chart-box{{padding:18px 0 12px}} .n-chart-box svg{{width:100%;height:245px;display:block}}
.n-quote{{font:700 26px/1.5 var(--ser);padding:14px 20px;border-left:5px solid var(--r);background:rgba(185,28,28,0.045);margin:6px 0 18px}}
.everest-box{{border-top:4px double var(--i);padding-top:22px;display:grid;grid-template-columns:520px 1fr;gap:30px;align-items:center}}
.everest-box svg{{width:100%;height:290px;display:block}}
.ev-copy .ev-ey{{font:700 17px var(--ser);letter-spacing:.14em;color:var(--b);margin-bottom:8px}}
.ev-copy h3{{font:700 44px/1.15 var(--ser);color:var(--r);margin-bottom:14px}}
.ev-copy p{{font:600 22px/1.6 var(--ser);margin-bottom:10px}}
.ev-copy .sub{{font:500 19px/1.55 var(--sans);color:var(--g)}}
.city-stage{{border-top:1.5px solid var(--line);border-bottom:1.5px solid var(--line);padding:16px 0;margin:14px 0;background:radial-gradient(ellipse,rgba(255,255,255,0.55),transparent 76%);text-align:center}}
.city-stage canvas{{width:964px;height:610px;display:block;margin:0 auto}}
.city-caption{{font:600 20px var(--ser);color:var(--b);letter-spacing:.08em;margin-top:6px}}
.c4-bottom{{display:grid;grid-template-columns:1.08fr 1fr;gap:28px}}
.c4-peak-box{{border:2px solid var(--r);padding:22px 24px;background:rgba(185,28,28,0.045)}}
.c4-peak-box .tag{{font:700 17px var(--ser);letter-spacing:.14em;color:var(--r)}}
.c4-peak-box .bigd{{font:700 54px/1.1 var(--ser);color:var(--r);margin:8px 0 4px}}
.c4-peak-box .val{{font:700 30px/1.25 var(--ser);color:var(--i)}}
.c4-peak-box p{{font:500 20px/1.55 var(--sans);color:var(--g);margin-top:12px}}
.c4-busy-box{{border-top:2px solid var(--i);padding-top:12px}}
.c4-busy-box h3{{font:700 24px var(--ser);margin-bottom:10px}}
.c4-busy-row{{display:flex;justify-content:space-between;align-items:baseline;padding:10px 0;border-bottom:1px dotted var(--line);font:700 24px var(--ser)}}
.c4-busy-row:first-of-type{{color:var(--r)}}
.c5-seals{{display:grid;grid-template-columns:repeat(3,1fr);gap:28px 24px;padding:28px 0 24px}}
.c5-seals .s-item{{text-align:center}}
.c5-seals .s-item:nth-child(odd){{transform:rotate(-5deg)}} .c5-seals .s-item:nth-child(even){{transform:rotate(4deg)}}
.c5-seals svg{{width:215px;height:215px;display:block;margin:0 auto}}
.c5-qr-panel{{border:2.5px solid var(--i);padding:30px 34px;background:rgba(255,252,244,0.75);display:flex;gap:34px;align-items:center}}
.c5-qr-wrap{{background:#fff;border:2px solid var(--i);padding:14px;flex-shrink:0}}
.c5-qr-wrap img{{width:230px;height:230px;display:block;image-rendering:pixelated}}
.c5-qr-info .ey{{font:700 18px var(--ser);letter-spacing:.14em;color:var(--r);margin-bottom:8px}}
.c5-qr-info h3{{font:700 38px/1.2 var(--ser);margin-bottom:12px}}
.c5-qr-info .url{{font:700 24px ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--b);margin-bottom:10px}}
.c5-qr-info .site{{font:600 22px ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--i);margin-bottom:14px}}
.c5-qr-info p{{font:500 20px/1.55 var(--sans);color:var(--g)}}
</style></head><body>

<div class="card" id="card1">
  <div>
    <div class="top-meta"><span>算 力 号 外 · 年度特刊</span><span id="c1-date"></span><span class="red" id="c1-no"></span></div>
    <div class="mast-title" id="c1-mast"></div>
    <div class="sub-strip"><span id="c1-sub"></span><span>100% 本地统计 · 零隐私泄露</span></div>
  </div>
  <div>
    <div class="c1-numbers">
      <div class="eyebrow">年度总用量 / THE YEAR IN TOKENS</div>
      <div class="giant" id="c1-giant"></div>
      <div class="money-row"><span class="usd" id="c1-usd"></span><span class="cny" id="c1-cny"></span><span class="hint">按官方 API 标价折算，非实付</span></div>
    </div>
    <div class="c1-art"><img src="{hero_uri}" alt=""><div class="cap" id="c1-cap"></div></div>
    <div class="c1-lead" id="c1-lead"></div>
  </div>
  <div>
    <div class="c1-facts" id="c1-facts"></div>
    <div class="foot" style="margin-top:16px"><span><b>01 / 05</b> · 头版总览</span><span class="next">左滑看主力模型榜 →</span></div>
  </div>
</div>

<div class="card" id="card2">
  <div class="sec-head">
    <div class="sec-left"><span class="sec-num">02</span><div><div class="sec-caps">THE MODEL INDEX / BY TOKEN VOLUME</div><div class="sec-h2">主力模型 TOP 8</div></div></div>
    <div class="sec-tag">按全年用量排序</div>
  </div>
  <div style="flex:1;display:flex;flex-direction:column;justify-content:center">
    <div class="m-head"><span>名次</span><span>模型 · 使用时段</span><span>Token 用量</span><span>等价美元 · 活跃</span></div>
    <div id="m-list"></div>
    <div class="m-note-box"><div class="k">年度观察 / EDITORIAL NOTE</div><p id="m-note"></p></div>
  </div>
  <div class="foot"><span><b>02 / 05</b> · 模型专版</span><span class="next">左滑看午夜作息与纸堆尺度 →</span></div>
</div>

<div class="card" id="card3">
  <div class="sec-head">
    <div class="sec-left"><span class="sec-num">03</span><div><div class="sec-caps">AFTER HOURS &amp; REAL-WORLD SCALE</div><div class="sec-h2">午夜作息与纸堆尺度</div></div></div>
    <div class="sec-tag">00:00 — 23:59</div>
  </div>
  <div>
    <div class="n-stats" id="c3-stats"></div>
    <div class="n-chart-box"><svg id="c3-hours" viewBox="0 0 960 230"></svg></div>
    <div class="n-quote" id="c3-quote"></div>
    <div class="everest-box"><svg id="c3-mount" viewBox="0 0 460 220"></svg><div class="ev-copy" id="c3-ev"></div></div>
  </div>
  <div class="foot"><span><b>03 / 05</b> · 午夜档案</span><span class="next">左滑看 365 天算力版画城 →</span></div>
</div>

<div class="card" id="card4">
  <div class="sec-head">
    <div class="sec-left"><span class="sec-num">04</span><div><div class="sec-caps">THE CITY AT SCALE / 365 DAYS</div><div class="sec-h2">365 天算力版画城</div></div></div>
    <div class="sec-tag">一日一栋 · 十二个月</div>
  </div>
  <div style="flex:1;display:flex;flex-direction:column;justify-content:center">
    <div class="city-stage"><canvas id="c4-city" width="1928" height="1220"></canvas><div class="city-caption">一日一栋　·　4×3 月度街区　·　楼高按平方根缩放</div></div>
    <div class="c4-bottom">
      <div class="c4-peak-box" id="c4-peak"></div>
      <div class="c4-busy-box"><h3>全年最忙五日</h3><div id="c4-busy"></div></div>
    </div>
  </div>
  <div class="foot"><span><b>04 / 05</b> · 算力版画城</span><span class="next">左滑领取开源同款 Skill →</span></div>
</div>

<div class="card" id="card5">
  <div class="sec-head">
    <div class="sec-left"><span class="sec-num">05</span><div><div class="sec-caps">THE COLLECTOR’S EDITION / OPEN SOURCE</div><div class="sec-h2">年度印章与开源同款</div></div></div>
    <div class="sec-tag" id="c5-no"></div>
  </div>
  <div style="flex:1;display:flex;flex-direction:column;justify-content:space-evenly">
    <div class="c5-seals" id="c5-seals"></div>
    <div class="c5-qr-panel">
      <div class="c5-qr-wrap"><img src="{qr_uri}" alt="QR"></div>
      <div class="c5-qr-info">
        <div class="ey">OPEN-SOURCE AGENT SKILL</div>
        <h3>扫码生成你的<br><span id="c5-yr"></span> AI 年度报告</h3>
        <div class="url" id="c5-repo"></div>
        <div class="site" id="c5-site"></div>
        <p>100% 本地脚本统计，零原始聊天上传。支持 Claude Code、Codex、Antigravity、Cursor、Hermes、Gemini CLI。</p>
      </div>
    </div>
  </div>
  <div class="foot"><span id="c5-foot"></span><span class="blue">开源 Skill 一键生成同款图文与视频</span></div>
</div>

<script>
{shared_js}
const [gNum, gUnit] = fmtTokParts(D.total_tokens);
document.getElementById('c1-date').textContent = D.year + ' 年 12 月 31 日';
document.getElementById('c1-no').textContent = 'NO. ' + D.year;
document.getElementById('c1-mast').textContent = PAPER_TITLE;
document.getElementById('c1-sub').textContent = '个人 AI 使用年报 · ' + D.year + ' 全年实测';
document.getElementById('c1-giant').innerHTML = gNum + '<span>' + gUnit + '</span>';
document.getElementById('c1-usd').textContent = usdInt(D.total_cost);
document.getElementById('c1-cny').textContent = cnyWan(D.total_cost);
document.getElementById('c1-cap').textContent = 'Fig. 01　' + D.avg_end + ' 的值班室　·　The Night Desk';
document.getElementById('c1-lead').innerHTML =
  `${{D.active_days}} 天开机，${{D.late_night_days}} 个凌晨灯火未熄。<br>` +
  `最长连续使用 <span class="red">${{D.longest_streak.days}} 天</span>，单日最高 <span class="red">${{fmtTok(peakDay[1])}}</span>（${{peakDay[0]}}）。<br>` +
  `全年共完成 ${{D.total_calls.toLocaleString('en-US')}} 轮对话，缓存命中率 ${{D.cache_hit_pct.toFixed(1)}}%。`;
document.getElementById('c1-facts').innerHTML = [
  [D.active_days, '/365', '全年活跃天'],
  [D.cache_hit_pct.toFixed(1), '%', '缓存命中率'],
  [D.device_count, ' 台', '接入设备'],
  [fmtCalls(D.total_calls), '', '全年对话轮']
].map(([v,u,t]) => `<div class="c1-fact"><strong>${{v}}<small>${{u}}</small></strong><span>${{t}}</span></div>`).join('');

// Card 2
const maxTok = Math.max(1, ...(models.map(m => m.tokens)));
document.getElementById('m-list').innerHTML = models.map((m,j)=>`
  <div class="m-row ${{j===0?'top1':''}}">
    <div class="m-rank">${{pad(j+1)}}</div>
    <div class="m-name-col">${{emblem(m.name)}}<div><div class="m-name">${{m.name}}</div><div class="m-dates">${{m.first.slice(5)}} — ${{m.last.slice(5)}}</div></div></div>
    <div class="m-tok-col"><div class="m-tok">${{fmtTok(m.tokens)}}</div><div class="m-bar-wrap"><div class="m-bar" style="width:${{(100*m.tokens/maxTok).toFixed(1)}}%"></div></div></div>
    <div class="m-cost-col"><div class="m-usd">${{usd(m.cost)}}</div><div class="m-days">${{m.active_days}} 活跃天</div></div>
  </div>
`).join('');
const m1 = models[0];
document.getElementById('m-note').innerHTML = m1
  ? `<span class="red">${{m1.name}}</span> 以 <b>${{fmtTok(m1.tokens)}}</b> 登上全年用量榜首（活跃 ${{m1.active_days}} 天，等价 ${{usd(m1.cost)}}），是今年最核心的主力引擎。`
  : '全年多模型协同运行，按真实 Token 用量排序。';

// Card 3
document.getElementById('c3-stats').innerHTML = [
  ['平均启动', D.avg_start, false], ['时段峰值', pad(D.peak_hour)+':00', false],
  ['平均收工', D.avg_end, true], ['凌晨在线', D.late_night_days+' 夜', false],
  ['最长连续', D.longest_streak.days+' 天', false]
].map(([l,v,r]) => `<div class="n-stat"><label>${{l}}</label><strong class="${{r?'red':''}}">${{v}}</strong></div>`).join('');

const hMax = Math.max(10, ...D.hourly_calls);
const hStep = Math.ceil(hMax / 4 / 100) * 100 || 10;
document.getElementById('c3-hours').innerHTML =
  many(5, i => `<path stroke="#b7ae9a" stroke-dasharray="3 4" d="M0 ${{194-i*44}}H960"/><text x="956" y="${{189-i*44}}" text-anchor="end" font-size="16" fill="#686252" font-family="Times New Roman,serif">${{fmtCalls(hStep*i)}}</text>`) +
  D.hourly_calls.map((n, i) => {{
    const x = 8 + i * 38.2;
    const bh = (n / (hStep * 4)) * 176;
    const col = i === D.peak_hour ? red : (i < 6 || i > 21 ? blue : ink);
    return `<rect x="${{x}}" width="26" y="${{194-bh}}" height="${{bh}}" fill="${{col}}"/><text x="${{x+13}}" y="220" font-size="18" font-weight="700" font-family="Times New Roman,serif" text-anchor="middle" fill="${{col}}">${{pad(i)}}</text>`;
  }}).join('') + '<path stroke="#23201c" stroke-width="2" d="M0 194H960"/>';

document.getElementById('c3-quote').innerHTML = D.latest_day
  ? `全年最晚一次收工记录在 <span class="red">${{D.latest_day}} ${{D.latest_time}}</span>。<br>平均 ${{D.avg_start}} 开机，${{D.avg_end}} 收工，${{pad(D.peak_hour)}}:00 火力最猛。`
  : `平均 ${{D.avg_start}} 开机，${{D.avg_end}} 收工，${{pad(D.peak_hour)}}:00 为全天对话峰值。`;

function buildSummit() {{
  let seed=45345; const rnd=()=>((seed=seed*16807%2147483647)/2147483647);
  const maxVal = Math.max(paperMeters, refMeters) * 1.05;
  const pH = Math.max(24, 180 * (paperMeters / maxVal));
  const rH = Math.max(24, 180 * (refMeters / maxVal));
  const peakY = 198 - rH, stackTop = 198 - pH;
  const tx=(x,y,t,c=ink,z=16)=>'<text x="'+x+'" y="'+y+'" font-size="'+z+'" font-weight="700" font-family="Times New Roman,Songti SC,serif" fill="'+c+'">'+t+'</text>';
  let s='<g stroke="#777063" stroke-width=".9" fill="none">'+path('M7 198H455M21 18v180M16 18h10M16 198h10')+many(17,j=>path('M21 '+(18+j*11)+'h5'))+'<path stroke-dasharray="3 3" d="M21 '+stackTop+'H145M21 '+peakY+'H434"/></g>';
  function ridge(a,b,x,y,n){{if(n===0)return 'L'+x+' '+y;let u=(a+x)/2,v=(b+y)/2+(rnd()-.5)*Math.hypot(a-x,b-y)*.29;return ridge(a,b,u,v,n-1)+ridge(u,v,x,y,n-1)}}
  for(let [x,y,w] of [[210,Math.min(185,peakY+42),105],[389,Math.min(185,peakY+40),71],[309,peakY,145]]){{
    let left=ridge(x,y,x-w,198,6),right=ridge(x,y,x+w,198,6);
    s+='<g stroke="'+ink+'" fill="'+paper+'" stroke-width="1"><path d="M'+x+' '+y+left+'H'+(x+w)+' L'+x+' '+y+right+'Z"/>';
    for(let j=0;j<53;j++){{
      let k=(j+1)/54,l=x+k*w,yy=y+k*(198-y),ex=x+w*(k*.97-.35*rnd());
      s+='<path fill="none" stroke-width="'+(.35+rnd()*.75)+'" d="M'+l+' '+yy+ridge(l,yy,ex,198,4)+'"/>';
      let a=x-k*w;
      s+='<path fill="none" stroke-width=".55" d="M'+a+' '+yy+ridge(a,yy,a-w*rnd()*.16,yy+(198-yy)*rnd()*.7,4)+'"/>';
    }}
    s+='</g>';
  }}
  const nSheets = Math.max(12, Math.min(77, Math.round(pH / 2.4)));
  const dh = pH / nSheets;
  s+='<g stroke="'+ink+'" stroke-width=".9" fill="#fffaf1">'+many(nSheets,j=>{{const y=198-j*dh,x=61+rnd()*2;return path('M'+x+' '+y+'h62l12 -5v-'+dh+'h-62l-12 5ZM'+x+' '+(y-dh)+'h62l12 -5M'+(x+62)+' '+y+'v-'+dh)}})+'</g>'+tx(146,Math.max(28,stackTop+10),paperLabel,red,23)+tx(322,Math.max(26,peakY-6),refLabel,blue,19)+tx(71,216,'A4 纸')+tx(294,216,refName);
  return s;
}}
document.getElementById('c3-mount').innerHTML = buildSummit();
document.getElementById('c3-ev').innerHTML = `
  <div class="ev-ey">把全年用量印在 A4 纸上</div>
  <h3>${{paperTitle}}<br>约 ${{paperRatio}} 座${{refName}}</h3>
  <p>约 ${{sheetsLabel}} A4 纸（每页 500 Token，每张厚 0.1 毫米）。</p>
  <p class="sub">${{peakDay[0]}} 单日就能垒起约 ${{Math.round(peakDayMeters).toLocaleString('en-US')}} 米。</p>
`;

// Card 4: 3D City
const months = Array.from({{length:12}},(_,i)=>days.findIndex(d=>d[0]===pad(i+1)+'-01'));
const blocks = days.map((d,i)=>{{let m=+d[0].slice(0,2)-1,j=i-(months[m]>=0?months[m]:0)+(new Date(D.year,m,1).getDay()+6)%7;return {{m,r:Math.floor(j/7),c:j%7,i}}}});
document.getElementById('c4-peak').innerHTML = `
  <div class="tag">全年最高塔 / ANNUAL PEAK</div>
  <div class="bigd">${{peakDay[0].replace('-',' 月 ')}} 日</div>
  <div class="val">${{fmtTok(peakDay[1])}} Tokens · ${{usd(peakDay[2])}}</div>
  <p>当天对话 ${{peakDay[3].toLocaleString('en-US')}} 轮，拿下全年单日算力最高峰。</p>
`;
document.getElementById('c4-busy').innerHTML = busy.map((d,idx)=>`<div class="c4-busy-row"><span>${{pad(idx+1)}}　${{d[0]}}</span><span>${{fmtTok(d[1])}}　<small style="color:#686252;font-size:18px">${{usdInt(d[2])}}</small></span></div>`).join('');

function drawCityCard(g, w, h) {{
  const data = blocks.map(b=>({{...b, v: days[b.i][1]}}));
  const max = Math.max(1, ...data.map(b=>b.v));
  const theta = 0.7854, cos = Math.cos(theta), sin = Math.sin(theta), depth = 0.50;
  const pos = (x,y) => [x*cos - y*sin, x*sin + y*cos];
  const project = (x,y) => {{ let [a,b] = pos(x,y); return [a, b*depth]; }};
  const base = m => [((m%4)*7.9 - Math.floor(m/4)*0.3), Math.floor(m/4)*7.1];
  const plans = Array.from({{length:12}}, (_,m)=>m);
  const coords = plans.flatMap(m=>{{ let [x,y]=base(m); return [[-1,-1],[7,-1],[7,6],[-1,6]].map(([a,b])=>project(x+a,y+b)); }});
  const xs=coords.map(p=>p[0]), ys=coords.map(p=>p[1]);
  const minx=Math.min(...xs), miny=Math.min(...ys), rx=Math.max(...xs)-minx, ry=Math.max(...ys)-miny;
  const bw = Math.min((w-40)/rx, (h-50)*0.68/ry), rise = (h-40-ry*bw)*0.92 + ry*bw*0.24;
  let buildings = data.map(b=>{{
    const [a,t]=base(b.m), x=a+b.c, y=t+b.r, [u,v]=project(x,y);
    return {{...b, x, y, u, vert:v, z: b.v ? Math.max(2, Math.sqrt(b.v/max)*rise) : 0}};
  }}).sort((a,b)=>a.vert-b.vert);
  let y0 = Math.min(miny*bw, ...buildings.map(b=>b.vert*bw - b.z)), y1 = (miny+ry)*bw;
  const scale = Math.min(1, (h-55)/(y1-y0)), unit = bw*scale;
  const screen = (x,y,z=0) => {{ let [u,v]=project(x,y); return [w/2 + (u-minx-rx/2)*unit, h/2 + (v*bw-(y0+y1)/2)*scale - z*scale + 10]; }};
  const rect = (x,y,r,z=0) => [[-r,-r],[r,-r],[r,r],[-r,r]].map(([a,b])=>screen(x+a,y+b,z));
  const poly=(a,f,st=ink,l=.9)=>{{g.beginPath();a.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath();if(f){{g.fillStyle=f;g.fill()}}if(st){{g.strokeStyle=st;g.lineWidth=l;g.stroke()}}}};
  const line=(x,y,a,b,c=ink,l=.8)=>{{g.strokeStyle=c;g.lineWidth=l;g.beginPath();g.moveTo(x,y);g.lineTo(a,b);g.stroke()}};
  let tile=document.createElement('canvas'); tile.width=tile.height=7;
  let tc=tile.getContext('2d'); tc.strokeStyle='#272522b8'; tc.lineWidth=1.25;
  tc.beginPath(); tc.moveTo(-1,8); tc.lineTo(8,-1); tc.moveTo(-1,1); tc.lineTo(1,-1); tc.moveTo(6,8); tc.lineTo(8,6); tc.stroke();
  const hatch = g.createPattern(tile,'repeat');
  for(let m of plans) {{
    let [x,y]=base(m);
    let plate=[[-.74,-.74],[6.74,-.74],[6.74,5.74],[-.74,5.74]].map(([a,b])=>screen(x+a,y+b));
    poly(plate.map(([a,b])=>[a,b+4]),'#b7b3a8',ink,.8); poly(plate,'#e7e3d9',ink,1.0);
  }}
  for(let b of buildings) {{
    if(!b.z) continue;
    let off=Math.min(b.z*.26, unit*2.5);
    poly([...rect(b.x,b.y,.39).slice(0,2),...rect(b.x,b.y,.39).slice(2).map(([a,t])=>[a+off,t+off*.26])],'#3d382d2d',null);
  }}
  for(let b of buildings) {{
    const {{x,y,z,i}}=b, cl=i===peakIdx?red:null, r=.397;
    if(!z){{ poly(rect(x,y,.33),'#d4d0c5',null); continue; }}
    const tower=(r,s0,s1)=>{{
      let bot=rect(x,y,r,s0), top=rect(x,y,r,s1);
      for(let j=0;j<4;j++){{
        let k=(j+1)%4, a=bot[j], d=bot[k], e=top[k], f=top[j];
        if(d[0]>=a[0]) continue;
        let shade=d[1]>a[1], face=[a,d,e,f];
        poly(face, cl||(shade?'#bdbbb3':'#f9f8f3'), ink, .9);
        if(shade) poly(face, hatch, null);
        if(cl&&!shade) poly(face, '#fff3', null);
      }}
      poly(top, cl||'#fffef7', ink, .9);
    }};
    if(z*scale>56){{tower(r,0,z*.8);tower(.32,z*.8,z*.94);tower(.22,z*.94,z)}} else tower(r,0,z);
  }}
  const pk = buildings.find(b=>b.i===peakIdx);
  if(pk) {{
    let [x,y]=screen(pk.x,pk.y,pk.z), tx=x>w-220?x-195:x+88, ty=Math.max(24,y-24);
    line(x,y,x,ty,red,2); line(x,ty,tx,ty,red,2);
    g.fillStyle=paper; g.fillRect(tx-4,ty-18,185,34);
    g.fillStyle=red; g.font='700 25px "Times New Roman","Songti SC",serif'; g.textAlign='left';
    g.fillText(peakDay[0]+' · '+fmtTok(peakDay[1]), tx+2, ty+8);
  }}
}}
const c4=document.getElementById('c4-city'), c4g=c4.getContext('2d'); c4g.scale(2,2); drawCityCard(c4g,964,610);

// Card 5
document.getElementById('c5-no').textContent = 'NO. ' + D.year;
document.getElementById('c5-yr').textContent = D.year;
document.getElementById('c5-repo').textContent = REPO_URL;
document.getElementById('c5-site').textContent = SITE_URL ? ('在线体验：' + SITE_URL) : '发给 Codex / Claude Code 即可一键生成';
document.getElementById('c5-foot').innerHTML = `<b>05 / 05</b> · ${{PAPER_TITLE}} ${{D.year}}`;
document.getElementById('c5-seals').innerHTML = awards.map((v,j)=>'<div class="s-item">'+sealSvg(v,j)+'</div>').join('');
</script></body></html>"""

    video_html = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"></head>
<body style="margin:0;background:#1c1a17">
<canvas id="vid" width="1080" height="1920"></canvas>
<img id="etch" hidden src="{hero_uri}">
<img id="qr" hidden src="{qr_uri}">
<script>
{shared_js}
const W=1080, H=1920, TOP_SAFE=160, BOT_SAFE=280, SY=TOP_SAFE, SH=H-TOP_SAFE-BOT_SAFE;
const ser='"Times New Roman","Songti SC","STSong",serif', sans='"PingFang SC","Helvetica Neue",sans-serif';
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const easeOut=t=>1-Math.pow(1-clamp(t),3);
const easeInOut=t=>{{ t=clamp(t); return t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2; }};
const easeBack=t=>{{ t=clamp(t); const c1=1.7,c3=c1+1; return 1+c3*Math.pow(t-1,3)+c1*Math.pow(t-1,2); }};

const months = Array.from({{length:12}},(_,i)=>days.findIndex(d=>d[0]===pad(i+1)+'-01'));
const blocks = days.map((d,i)=>{{let m=+d[0].slice(0,2)-1,j=i-(months[m]>=0?months[m]:0)+(new Date(D.year,m,1).getDay()+6)%7;return {{m,r:Math.floor(j/7),c:j%7,i}}}});
const cumTokens = []; let rs=0; for(let i=0;i<days.length;i++){{rs+=days[i][1];cumTokens.push(rs);}}
function svgImg(s){{ const im=new Image(); im.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(s); return im; }}
const marks = models.map(m => svgImg(emblem(m.name)));
const stamps = awards.map((v,j) => svgImg(sealSvg(v,j)));

function buildMountainOnly() {{
  let seed=45345; const rnd=()=>((seed=seed*16807%2147483647)/2147483647);
  const maxVal = Math.max(paperMeters, refMeters) * 1.05;
  const peakY = 198 - Math.max(24, 180 * (refMeters / maxVal));
  let s='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 460 220"><g stroke="#777063" stroke-width=".9" fill="none">'+path('M7 198H455M21 18v180M16 18h10M16 198h10')+many(17,j=>path('M21 '+(18+j*11)+'h5'))+'<path stroke-dasharray="3 3" d="M21 '+peakY+'H434"/></g>';
  function ridge(a,b,x,y,n){{if(n===0)return 'L'+x+' '+y;let u=(a+x)/2,v=(b+y)/2+(rnd()-.5)*Math.hypot(a-x,b-y)*.29;return ridge(a,b,u,v,n-1)+ridge(u,v,x,y,n-1)}}
  for(let [x,y,w] of [[210,Math.min(185,peakY+42),105],[389,Math.min(185,peakY+40),71],[309,peakY,145]]){{
    let left=ridge(x,y,x-w,198,6),right=ridge(x,y,x+w,198,6);
    s+='<g stroke="'+ink+'" fill="'+paper+'" stroke-width="1"><path d="M'+x+' '+y+left+'H'+(x+w)+' L'+x+' '+y+right+'Z"/>';
    for(let j=0;j<53;j++){{
      let k=(j+1)/54,l=x+k*w,yy=y+k*(198-y),ex=x+w*(k*.97-.35*rnd());
      s+='<path fill="none" stroke-width="'+(.35+rnd()*.75)+'" d="M'+l+' '+yy+ridge(l,yy,ex,198,4)+'"/>';
      let a=x-k*w;
      s+='<path fill="none" stroke-width=".55" d="M'+a+' '+yy+ridge(a,yy,a-w*rnd()*.16,yy+(198-yy)*rnd()*.7,4)+'"/>';
    }}
    s+='</g>';
  }}
  s+='<text x="322" y="'+Math.max(26,peakY-6)+'" font-size="18" font-weight="700" font-family="Times New Roman,Songti SC,serif" fill="'+blue+'">'+refLabel+'</text><text x="294" y="216" font-size="15" font-weight="700" font-family="Times New Roman,Songti SC,serif" fill="'+ink+'">'+refName+'</text></svg>';
  return svgImg(s);
}}
const mountainBg = buildMountainOnly();

const cv=document.getElementById('vid'), g=cv.getContext('2d');
let hatchPat=null;
function getHatch(){{
  if(!hatchPat){{const t=document.createElement('canvas');t.width=t.height=7;const c=t.getContext('2d');c.strokeStyle='#272522b8';c.lineWidth=1.25;c.beginPath();c.moveTo(-1,8);c.lineTo(8,-1);c.moveTo(-1,1);c.lineTo(1,-1);c.moveTo(6,8);c.lineTo(8,6);c.stroke();hatchPat=g.createPattern(t,'repeat');}}
  return hatchPat;
}}
const grainTile=document.createElement('canvas'); grainTile.width=grainTile.height=128;
const gc=grainTile.getContext('2d'); let gseed=1337;
for(let y=0;y<128;y+=2) for(let x=0;x<128;x+=2){{gseed=(gseed*16807)%2147483647;gc.fillStyle=`rgba(110,95,70,${{((gseed%255)/255)*0.045}})`;gc.fillRect(x,y,2,2);}}
const grainPat=g.createPattern(grainTile,'repeat');

function txt(s,x,y,size=24,col=ink,align='left',weight=700,font=ser){{g.fillStyle=col;g.textAlign=align;g.font=`${{weight}} ${{size}}px ${{font}}`;g.fillText(s,x,y);}}
function rule(x,y,w,h=2,col=ink){{g.fillStyle=col;g.fillRect(x,y,w,h);}}

function drawStageFrame(progress, beatLabel) {{
  g.fillStyle=darkBg; g.fillRect(0,0,W,H);
  g.fillStyle=paper; g.fillRect(0,SY,W,SH);
  g.fillStyle=grainPat; g.fillRect(0,SY,W,SH);
  g.fillStyle='#c2b49a'; g.fillRect(0,SY,W,3); g.fillRect(0,SY+SH-3,W,3);
  g.fillStyle='rgba(255,255,255,0.16)'; g.fillRect(48,SY-18,W-96,4);
  g.fillStyle=red; g.fillRect(48,SY-18,(W-96)*progress,4);
  g.fillStyle='rgba(246,239,223,0.72)'; g.font=`600 22px ${{ser}}`; g.textAlign='left';
  g.fillText(PAPER_TITLE+' · '+D.year, 48, SY+SH+44);
  g.textAlign='right'; g.fillStyle='rgba(246,239,223,0.55)';
  g.fillText(beatLabel, W-48, SY+SH+44);
}}
function drawSectionHeader(num,caps,title,tag,alpha=1){{
  g.save(); g.globalAlpha=alpha; const x=56, y=SY+48;
  txt(num,x,y+58,66,red,'left','italic 700'); rule(x+86,y+6,2,62,line);
  txt(caps,x+108,y+20,17,blue,'left',700); txt(title,x+108,y+64,46,ink,'left',700);
  txt(tag,W-56,y+62,19,muted,'right',700); rule(x,y+84,W-112,3,ink); rule(x,y+90,W-112,1,ink);
  g.restore();
}}

function drawBeat1(lt){{
  const x=56, w=W-112;
  const pMast=easeOut(lt/0.45), pNum=easeOut((lt-0.15)/1.35), pMoney=easeOut((lt-0.85)/0.55), pArt=easeOut((lt-0.45)/0.85), pCopy=easeOut((lt-1.45)/0.7), pFacts=easeOut((lt-1.9)/0.65);
  g.save(); g.globalAlpha=pMast;
  txt('算 力 号 外 · 年度特刊',x,SY+64,21,ink,'left',700);
  txt(D.year+' 年 12 月 31 日',W/2,SY+64,20,muted,'center',600);
  txt('NO. '+D.year,W-x,SY+64,21,red,'right',700); rule(x,SY+78,w,2);
  txt(PAPER_TITLE,W/2,SY+158,72,ink,'center',700); rule(x,SY+176,w,4); rule(x,SY+183,w,1);
  g.restore();

  const curTok = Math.round(D.total_tokens * pNum);
  const [nStr, uStr] = fmtTokParts(curTok);
  const valUsd = Math.round(D.total_cost * easeOut((lt-0.55)/1.0));
  g.save(); g.globalAlpha=clamp(lt/0.3);
  rule(x,SY+225,32,3,red); txt('年度总用量  /  THE YEAR IN TOKENS',x+44,SY+233,21,red,'left',700);
  txt(nStr,x-4,SY+372,148,ink,'left',700);
  const nw = g.measureText(nStr).width;
  txt(uStr,x+Math.min(540, nw+18),SY+370,32,muted,'left',700);
  g.restore();

  g.save(); g.globalAlpha=pMoney;
  const uTxt = '$'+valUsd.toLocaleString('en-US');
  txt(uTxt,x,SY+446,62,red,'left',700);
  const uw = g.measureText(uTxt).width;
  txt(cnyWan(D.total_cost),x+uw+24,SY+444,36,ink,'left',700);
  txt('按官方 API 标价折算',W-x,SY+442,20,muted,'right',500,sans);
  g.restore();

  const etch=document.getElementById('etch');
  g.save(); g.globalAlpha=pArt; rule(x,SY+476,w,1,line);
  g.beginPath(); g.rect(x,SY+488,w,496); g.clip();
  const zScale=1.06-0.06*easeOut((lt-0.45)/2.8), aw=860*zScale, ah=490*zScale;
  g.globalCompositeOperation='multiply'; g.drawImage(etch,W/2-aw/2,SY+492+(490-ah)/2,aw,ah);
  g.restore();
  g.save(); g.globalAlpha=pArt;
  txt('Fig. 01　'+D.avg_end+' 的值班室　·　The Night Desk',W/2,SY+1012,19,muted,'center','italic 600');
  rule(x,SY+1028,w,1,line); g.restore();

  g.save(); g.globalAlpha=pCopy; const dy=(1-pCopy)*20;
  txt(`${{D.active_days}} 天开机，${{D.late_night_days}} 个凌晨灯火未熄。`,x,SY+1094+dy,32,ink,'left',700);
  txt(`最长连续使用 ${{D.longest_streak.days}} 天，累计 ${{D.total_calls.toLocaleString('en-US')}} 轮对话。`,x,SY+1146+dy,30,ink,'left',700);
  txt(`单日峰值 ${{fmtTok(peakDay[1])}}（${{peakDay[0]}}），等价 ${{usd(peakDay[2])}}。`,x,SY+1198+dy,30,red,'left',700);
  g.restore();

  g.save(); g.globalAlpha=pFacts; rule(x,SY+1246,w,3); rule(x,SY+1252,w,1);
  [[D.active_days+'/365','全年活跃天'],[D.cache_hit_pct.toFixed(1)+'%','缓存命中率'],[D.device_count+' 台','接入设备'],[fmtCalls(D.total_calls),'全年对话轮']].forEach(([v,lbl],i)=>{{
    const cx=x+w/8+i*(w/4); if(i>0) rule(x+i*(w/4),SY+1272,1,108,line);
    txt(v,cx,SY+1330,44,ink,'center',700); txt(lbl,cx,SY+1368,20,blue,'center',600,sans);
  }});
  g.restore();
}}

function drawBeat2(lt){{
  drawSectionHeader('02','THE MODEL INDEX / BY TOKEN VOLUME','主力模型 TOP 8','按全年用量排序',easeOut(lt/0.35));
  const x=56, w=W-112, topY=SY+172;
  txt('名次',x,topY,19,muted,'left',700,sans); txt('模型 · 使用时段',x+76,topY,19,muted,'left',700,sans);
  txt('Token 用量',W-260,topY,19,muted,'right',700,sans); txt('等价美元',W-x,topY,19,muted,'right',700,sans);
  rule(x,topY+14,w,2,ink);
  const maxTok=Math.max(1,...models.map(m=>m.tokens));
  models.forEach((m,j)=>{{
    const rowT=easeOut((lt-0.12-j*0.14)/0.45); if(rowT<=0) return;
    const y=topY+34+j*124, isTop=j===0, col=isTop?red:ink, offY=(1-rowT)*24;
    g.save(); g.globalAlpha=rowT;
    if(isTop){{g.fillStyle='rgba(185,28,28,0.065)';g.fillRect(x-14,y-6+offY,w+28,114);}}
    txt(pad(j+1),x+4,y+54+offY,34,isTop?red:muted,'left','italic 700');
    g.save(); g.globalCompositeOperation='multiply'; g.drawImage(marks[j],x+64,y+18+offY,54,54); g.restore();
    txt(m.name,x+132,y+48+offY,30,col,'left',700);
    txt(`${{m.first.slice(5)}} — ${{m.last.slice(5)}}  ·  ${{m.active_days}} 活跃天`,x+132,y+82+offY,19,muted,'left',500,sans);
    const barW=240, barX=W-260-barW, fillW=barW*(m.tokens/maxTok)*easeOut((lt-0.35-j*0.14)/0.65);
    txt(fmtTok(m.tokens),W-260,y+48+offY,34,isTop?red:blue,'right',700);
    g.fillStyle='#ded6c6'; g.fillRect(barX,y+66+offY,barW,12);
    g.fillStyle=isTop?red:blue; g.fillRect(barX,y+66+offY,fillW,12);
    txt(usd(m.cost),W-x,y+56+offY,27,ink,'right',700);
    rule(x,y+108+offY,w,isTop?2:1,isTop?red:'#aba18e');
    g.restore();
  }});
  const m1=models[0];
  const noteT=easeOut((lt-1.75)/0.55);
  g.save(); g.globalAlpha=noteT; const ny=SY+1234;
  g.fillStyle='rgba(255,252,244,0.72)'; g.fillRect(x,ny,w,162);
  g.strokeStyle=ink; g.lineWidth=2; g.strokeRect(x,ny,w,162);
  txt('年度观察  /  EDITORIAL NOTE',x+26,ny+38,18,red,'left',700);
  if(m1){{
    txt(`全年第一主力：${{m1.name}}（活跃 ${{m1.active_days}} 天），`,x+26,ny+84,28,ink,'left',700);
    txt(`以 ${{fmtTok(m1.tokens)}} 登上榜首，等价 ${{usd(m1.cost)}}。`,x+26,ny+128,28,red,'left',700);
  }}
  g.restore();
}}

function drawBeat3(lt){{
  drawSectionHeader('03','AFTER HOURS & REAL-WORLD SCALE','午夜作息与纸堆尺度','00:00 — 23:59',easeOut(lt/0.3));
  const x=56, w=W-112;
  g.save(); g.globalAlpha=easeOut(lt/0.5);
  [[D.avg_start,'平均启动',false],[pad(D.peak_hour)+':00','时段峰值',false],[D.avg_end,'平均收工',true],[D.late_night_days+' 夜','凌晨在线',false],[D.longest_streak.days+' 天','最长连续',false]].forEach(([v,lbl,isR],i)=>{{
    const cx=x+w/10+i*(w/5); if(i>0) rule(x+i*(w/5),SY+178,1,86,line);
    txt(lbl,cx,SY+200,19,muted,'center',600,sans); txt(v,cx,SY+252,42,isR?red:ink,'center',700);
  }});
  rule(x,SY+278,w,1,line); g.restore();

  const baseY=SY+560, hMax=Math.max(10,...D.hourly_calls), hStep=Math.ceil(hMax/4/100)*100||10;
  for(let i=0;i<5;i++){{
    const gy=baseY-i*56; g.strokeStyle='#c4bba8'; g.lineWidth=1; g.setLineDash([4,4]);
    g.beginPath(); g.moveTo(x,gy); g.lineTo(W-x,gy); g.stroke(); g.setLineDash([]);
    txt(fmtCalls(hStep*i),W-x,gy-6,16,muted,'right',600);
  }}
  D.hourly_calls.forEach((n,i)=>{{
    const bt=easeOut((lt-0.15-i*0.028)/0.55), bx=x+6+i*38.4, bh=(n/(hStep*4))*224*bt;
    const col=i===D.peak_hour?red:(i<6||i>21?blue:ink);
    g.fillStyle=col; g.fillRect(bx,baseY-bh,26,bh);
    txt(pad(i),bx+13,baseY+26,17,col,'center',700);
  }});
  rule(x,baseY,w,2,ink);

  g.save(); g.globalAlpha=easeOut((lt-0.85)/0.5);
  g.fillStyle='rgba(185,28,28,0.05)'; g.fillRect(x,SY+618,w,114); rule(x,SY+618,6,114,red);
  txt(D.latest_day?`全年最晚一次收工：${{D.latest_day}} ${{D.latest_time}}。`:`平均收工时间：${{D.avg_end}}。`,x+26,SY+666,28,ink,'left',700);
  txt(`全天 ${{pad(D.peak_hour)}}:00 火力最猛，共 ${{D.late_night_days}} 个凌晨灯火未熄。`,x+26,SY+710,28,red,'left',700);
  g.restore();

  const evY=SY+772; rule(x,evY,w,3); rule(x,evY+6,w,1);
  const evT=easeOut((lt-1.05)/0.5), stackT=easeOut((lt-1.2)/1.45);
  g.save(); g.globalAlpha=evT;
  const mx=x-10, my=evY+46, mw=560, mh=268;
  g.save(); g.globalCompositeOperation='multiply'; g.drawImage(mountainBg,mx,my,mw,mh); g.restore();

  const maxVal=Math.max(paperMeters,refMeters)*1.05;
  const targetH=Math.max(30,219*(paperMeters/maxVal));
  const sheetsTotal=Math.max(18,Math.min(72,Math.round(targetH/3)));
  const curSheets=Math.floor(sheetsTotal*stackT);
  const sxBase=mx+74, syBase=my+241, dh=targetH/sheetsTotal;
  g.strokeStyle=ink; g.lineWidth=1.1; g.fillStyle='#fffaf1';
  for(let j=0;j<curSheets;j++){{
    const yy=syBase-j*dh, xx=sxBase+((j*7)%3);
    g.beginPath(); g.moveTo(xx,yy); g.lineTo(xx+76,yy); g.lineTo(xx+90,yy-6);
    g.lineTo(xx+90,yy-6-dh); g.lineTo(xx+14,yy-6-dh); g.lineTo(xx,yy-dh);
    g.closePath(); g.fill(); g.stroke();
  }}
  const curMeters = paperMeters * stackT;
  const curLbl = paperKm >= 1 ? (curMeters/1000).toFixed(1)+' km' : Math.round(curMeters)+' m';
  const topStackY = syBase - curSheets*dh;
  if(curSheets>3){{
    g.strokeStyle=red; g.lineWidth=1.5; g.setLineDash([4,4]);
    g.beginPath(); g.moveTo(mx+25,topStackY); g.lineTo(sxBase+98,topStackY); g.stroke(); g.setLineDash([]);
    txt(curLbl,sxBase+104,Math.max(my+26,topStackY+8),28,red,'left',700);
  }}
  txt('A4 纸堆',sxBase+38,my+264,18,ink,'center',700);

  const rx=x+558;
  txt('把全年用量印在 A4 纸上',rx,evY+90,21,blue,'left',700);
  txt(paperTitle,rx,evY+158,54,red,'left',700);
  txt('约 '+paperRatio+' 座'+refName,rx,evY+214,36,ink,'left',700);
  txt('约 '+sheetsLabel+' A4 纸。',rx,evY+266,24,ink,'left',600);
  txt('每页 500 Token，厚 0.1 毫米。',rx,evY+304,22,muted,'left',500,sans);

  g.globalAlpha=easeOut((lt-2.15)/0.5);
  rule(x,SY+1146,w,1,line);
  txt(`${{peakDay[0]}} 单日用量 ${{fmtTok(peakDay[1])}} —— 仅这一天，就能垒起约 ${{Math.round(peakDayMeters).toLocaleString('en-US')}} 米高。`,W/2,SY+1204,26,red,'center',700);
  g.restore();
}}

function drawBeat4(lt){{
  drawSectionHeader('04','THE CITY AT SCALE / 365 DAYS','365 天算力版画城','一日一栋 · 逐日生长',easeOut(lt/0.25));
  const x=56, w=W-112;
  const growProg=easeInOut(lt/3.35);
  const curDay=Math.min(days.length-1, Math.floor(growProg*days.length));
  const curMonth=+days[curDay][0].slice(0,2);
  const theta=0.62+0.30*easeInOut(lt/4.6);

  const tkY=SY+186;
  txt(`${{D.year}} - ${{days[curDay][0]}}`,x,tkY,44,red,'left',700);
  txt(`累计 ${{fmtTok(cumTokens[curDay])}}`,W/2,tkY,36,ink,'center',700);
  txt(`第 ${{curMonth}} 月`,W-x,tkY,34,blue,'right',700);
  rule(x,tkY+18,w,1.5,line);

  const stageX=56, stageY=SY+220, sw=968, sh=820;
  g.save(); g.translate(stageX,stageY);
  const data=blocks.map(b=>({{...b, v:days[b.i][1]}}));
  const max=Math.max(1,...data.map(b=>b.v));
  const cos=Math.cos(theta), sin=Math.sin(theta), depth=0.50;
  const pos=(a,b)=>[a*cos-b*sin, a*sin+b*cos], project=(a,b)=>{{let[u,v]=pos(a,b);return[u,v*depth];}};
  const base=m=>[((m%4)*7.9), Math.floor(m/4)*7.1];
  const plans=Array.from({{length:12}},(_,m)=>m);
  const coords=plans.flatMap(m=>{{let[bx,by]=base(m);return[[-1,-1],[7,-1],[7,6],[-1,6]].map(([a,b])=>project(bx+a,by+b));}});
  const xs=coords.map(p=>p[0]), ys=coords.map(p=>p[1]);
  const minx=Math.min(...xs), miny=Math.min(...ys), rx=Math.max(...xs)-minx, ry=Math.max(...ys)-miny;
  const bw=Math.min((sw-40)/rx,(sh-60)*0.64/ry), rise=(sh-50-ry*bw)*0.95+ry*bw*0.24;

  let buildings=data.map(b=>{{
    const [bx,by]=base(b.m), px=bx+b.c, py=by+b.r, [u,v]=project(px,py);
    const fullZ=b.v?Math.max(2.2,Math.sqrt(b.v/max)*rise):0;
    const z=fullZ*easeOut(clamp((growProg*days.length-b.i+12)/14));
    return {{...b, x:px, y:py, u, vert:v, z, shown:b.i<=curDay}};
  }}).sort((a,b)=>a.vert-b.vert);

  let y0=Math.min(miny*bw,...data.map(b=>{{const[bx,by]=base(b.m),[,v]=project(bx+b.c,by+b.r);return v*bw-(b.v?Math.sqrt(b.v/max)*rise:0);}}));
  let y1=(miny+ry)*bw;
  const scale=Math.min(1,(sh-60)/(y1-y0)), unit=bw*scale;
  const screen=(px,py,pz=0)=>{{let[u,v]=project(px,py);return[sw/2+(u-minx-rx/2)*unit,sh/2+(v*bw-(y0+y1)/2)*scale-pz*scale+18];}};
  const rect=(px,py,r,pz=0)=>[[-r,-r],[r,-r],[r,r],[-r,r]].map(([a,b])=>screen(px+a,py+b,pz));
  const poly=(a,f,st=ink,l=.9)=>{{g.beginPath();a.forEach(([px,py],i)=>i?g.lineTo(px,py):g.moveTo(px,py));g.closePath();if(f){{g.fillStyle=f;g.fill()}}if(st){{g.strokeStyle=st;g.lineWidth=l;g.stroke()}}}};
  const line2=(x1,y1,x2,y2,c=ink,l=1.5)=>{{g.strokeStyle=c;g.lineWidth=l;g.beginPath();g.moveTo(x1,y1);g.lineTo(x2,y2);g.stroke()}};
  const hatch=getHatch();

  for(let m of plans){{
    let [bx,by]=base(m);
    let plate=[[-.74,-.74],[6.74,-.74],[6.74,5.74],[-.74,5.74]].map(([a,b])=>screen(bx+a,by+b));
    poly(plate.map(([a,b])=>[a,b+4]),'#b7b3a8',ink,.75);
    poly(plate,m<curMonth?'#e7e3d9':'#efe9dc',ink,.9);
  }}
  for(let b of buildings){{
    if(!b.z) continue;
    let off=Math.min(b.z*.26,unit*2.5);
    poly([...rect(b.x,b.y,.39).slice(0,2),...rect(b.x,b.y,.39).slice(2).map(([a,t])=>[a+off,t+off*.26])],'#3d382d2a',null);
  }}
  for(let b of buildings){{
    const {{x:px,y:py,z,i}}=b, cl=(i===peakIdx&&curDay>=peakIdx)?red:null;
    if(!z){{if(b.shown)poly(rect(px,py,.32),'#d4d0c5',null);continue;}}
    const tower=(r,s0,s1)=>{{
      let bot=rect(px,py,r,s0), top=rect(px,py,r,s1);
      for(let j=0;j<4;j++){{
        let k=(j+1)%4, a=bot[j], d=bot[k], e=top[k], f=top[j];
        if(d[0]>=a[0]) continue;
        let shade=d[1]>a[1], face=[a,d,e,f];
        poly(face,cl||(shade?'#bdbbb3':'#f9f8f3'),ink,.85);
        if(shade) poly(face,hatch,null);
        if(cl&&!shade) poly(face,'#fff3',null);
      }}
      poly(top,cl||'#fffef7',ink,.85);
    }};
    if(z*scale>56){{tower(.397,0,z*.8);tower(.32,z*.8,z*.94);tower(.22,z*.94,z);}}else tower(.397,0,z);
  }}
  if(curDay>=peakIdx){{
    const pk=buildings.find(b=>b.i===peakIdx), pop=easeOut((curDay-peakIdx)/14);
    if(pk&&pop>0.05){{
      g.save(); g.globalAlpha=pop;
      let [px,py]=screen(pk.x,pk.y,pk.z), tx=px>sw-220?px-190:px+84, ty=Math.max(26,py-28);
      line2(px,py,px,ty,red,2.2); line2(px,ty,tx,ty,red,2.2);
      g.fillStyle=paper; g.fillRect(tx-4,ty-20,188,38);
      txt(peakDay[0]+' · '+fmtTok(peakDay[1]),tx+4,ty+8,26,red,'left',700);
      g.restore();
    }}
  }}
  g.restore();

  rule(x,SY+1068,w,2,ink);
  for(let m=0;m<12;m++){{
    const mw=(w-11*8)/12, mx=x+m*(mw+8), active=(m+1)===curMonth, past=(m+1)<curMonth;
    g.fillStyle=active?red:(past?ink:'transparent'); g.fillRect(mx,SY+1094,mw,42);
    g.strokeStyle=active?red:line; g.lineWidth=1.2; g.strokeRect(mx,SY+1094,mw,42);
    txt(`${{m+1}}月`,mx+mw/2,SY+1122,19,(active||past)?paper:ink,'center',700);
  }}
  g.save(); g.globalAlpha=Math.max(0.25,easeOut((lt-2.6)/0.6));
  g.fillStyle='rgba(185,28,28,0.055)'; g.fillRect(x,SY+1168,w,174);
  g.strokeStyle=red; g.lineWidth=2; g.strokeRect(x,SY+1168,w,174);
  txt(`全年最高塔 · ${{peakDay[0].replace('-',' 月 ')}} 日`,x+28,SY+1216,26,red,'left',700);
  txt(`单日 ${{fmtTok(peakDay[1])}} Tokens  /  ${{usd(peakDay[2])}}  /  ${{peakDay[3].toLocaleString('en-US')}} 轮`,x+28,SY+1268,32,ink,'left',700);
  txt('最忙五日：'+busy.map(d=>`${{d[0]}} (${{fmtTok(d[1])}})`).join(' · '),x+28,SY+1316,20,muted,'left',600,sans);
  g.restore();
}}

function drawBeat5(lt){{
  drawSectionHeader('05','THE COLLECTOR’S EDITION / OPEN SOURCE','年度印章与开源同款','NO. '+D.year,easeOut(lt/0.25));
  const x=56, w=W-112;
  stamps.forEach((im,j)=>{{
    const stT=clamp((lt-0.10-j*0.11)/0.28); if(stT<=0) return;
    const sc=1.38-0.38*easeBack(stT), col=j%3, row=Math.floor(j/3);
    const cx=x+w/6+col*(w/3), cy=SY+318+row*260;
    g.save(); g.globalAlpha=clamp(stT*2.5); g.translate(cx,cy);
    g.rotate((j%2?4:-5)*Math.PI/180); g.scale(sc,sc); g.globalCompositeOperation='multiply';
    g.drawImage(im,-110,-110,220,220); g.restore();
  }});
  const qT=easeOut((lt-0.65)/0.5);
  g.save(); g.globalAlpha=qT; const qy=SY+770+(1-qT)*32;
  g.fillStyle='rgba(255,252,244,0.85)'; g.fillRect(x,qy,w,390);
  g.strokeStyle=ink; g.lineWidth=3; g.strokeRect(x,qy,w,390);
  g.fillStyle='#fff'; g.fillRect(x+36,qy+52,286,286);
  g.strokeStyle=ink; g.lineWidth=2; g.strokeRect(x+36,qy+52,286,286);
  g.imageSmoothingEnabled=false; g.drawImage(document.getElementById('qr'),x+52,qy+68,254,254); g.imageSmoothingEnabled=true;

  const tx=x+360;
  txt('OPEN-SOURCE AGENT SKILL',tx,qy+88,19,red,'left',700);
  txt('扫码生成你的',tx,qy+148,44,ink,'left',700);
  txt(D.year+' AI 年度报告',tx,qy+204,44,ink,'left',700);
  txt(REPO_URL,tx,qy+260,24,blue,'left',700,'ui-monospace,Menlo,monospace');
  txt(SITE_URL?('在线体验：'+SITE_URL):'开源脚本 · 一键生成图文与竖屏视频',tx,qy+302,22,ink,'left',600,'ui-monospace,Menlo,monospace');
  txt('100% 本地统计零上传 · 支持 Claude / Codex / Cursor 等',tx,qy+344,19,muted,'left',500,sans);
  rule(x,SY+1230,w,3); rule(x,SY+1236,w,1);
  txt(`${{fmtTok(D.total_tokens)}} TOKENS  ·  ${{D.active_days}} DAYS  ·  ${{D.late_night_days}} NIGHTS`,W/2,SY+1296,28,ink,'center',700);
  txt(D.year+' 算力号外 · 祝新年快乐',W/2,SY+1344,26,red,'center',700);
  g.restore();
}}

window.renderFrame = function(t) {{
  let label = t<3.6?'01 / 头版总览':t<7.2?'02 / 主力模型 TOP 8':t<10.6?'03 / 午夜作息与纸堆尺度':t<15.2?'04 / 365 天算力版画城':'05 / 印章与开源同款';
  drawStageFrame(clamp(t/18.0), label);
  if(t<3.6) drawBeat1(t);
  else if(t<7.2) drawBeat2(t-3.6);
  else if(t<10.6) drawBeat3(t-7.2);
  else if(t<15.2) drawBeat4(t-10.6);
  else drawBeat5(t-15.2);
}};
window.assetsReady = Promise.all([document.getElementById('etch'),document.getElementById('qr'),...marks,...stamps,mountainBg].map(im=>im.decode().catch(()=>{{}})));
</script></body></html>"""
    return cards_html, video_html


def main():
    ap = argparse.ArgumentParser(description="Render 5x 3:4 social cards + 18s 9:16 vertical animated MP4 from wrapped_data.json")
    ap.add_argument("--data", required=True, help="Path to wrapped_data.json produced by scripts/collect.py")
    ap.add_argument("--out", default="./social-pack", help="Output directory (default: ./social-pack)")
    ap.add_argument("--hero", default="", help="Optional custom hero artwork path (PNG/WebP/JPG); falls back to built-in engraving SVG")
    ap.add_argument("--qr-img", default="", help="Optional custom QR code image path")
    ap.add_argument("--repo-url", default="github.com/ketchupz1999/ai-wrapped", help="Repo URL displayed on closing card")
    ap.add_argument("--site-url", default="", help="Optional interactive web demo URL displayed on closing card")
    ap.add_argument("--title", default="THE COMPUTE GAZETTE", help="Masthead title")
    ap.add_argument("--fps", type=int, default=30, help="Video FPS (default: 30)")
    ap.add_argument("--cards-only", action="store_true", help="Only render the 5x 3:4 PNG cards (no ffmpeg required)")
    ap.add_argument("--video-only", action="store_true", help="Only render the 9:16 vertical MP4 video")
    args = ap.parse_args()

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("ERR: playwright is required. Install with: pip install playwright && playwright install chromium", file=sys.stderr)
        sys.exit(1)

    if not args.cards_only and not shutil.which("ffmpeg"):
        print("ERR: ffmpeg not found in PATH. Install ffmpeg (e.g. `brew install ffmpeg`) or pass --cards-only.", file=sys.stderr)
        sys.exit(1)

    raw = json.loads(pathlib.Path(args.data).read_text(encoding="utf-8"))
    payload = normalize_data(raw)
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    hero_uri = load_image_uri(args.hero) if args.hero else (
        "data:image/svg+xml;base64," + base64.b64encode(FALLBACK_HERO_SVG.encode("utf-8")).decode("ascii")
    )
    qr_uri = load_image_uri(args.qr_img) if args.qr_img else DEFAULT_QR_URI
    cards_html, video_html = build_htmls(payload, hero_uri, qr_uri, args.repo_url, args.site_url, args.title)

    cards_tmp = out / "_tmp_cards.html"
    video_tmp = out / "_tmp_video.html"

    with sync_playwright() as p:
        browser = p.chromium.launch()
        if not args.video_only:
            cards_tmp.write_text(cards_html, encoding="utf-8")
            page = browser.new_page(viewport={"width": 1080, "height": 1440}, device_scale_factor=1)
            page.goto(cards_tmp.as_uri(), wait_until="load")
            page.wait_for_timeout(350)
            for cid, fn in [
                ("card1", "01-cover.png"),
                ("card2", "02-models.png"),
                ("card3", "03-night-scale.png"),
                ("card4", "04-city-3d.png"),
                ("card5", "05-seals-qr.png"),
            ]:
                dst = out / fn
                page.locator(f"#{cid}").screenshot(path=str(dst))
                print(f"OK card: {dst} ({dst.stat().st_size // 1024} KB)")
            page.close()
            cards_tmp.unlink(missing_ok=True)

        if not args.cards_only:
            video_tmp.write_text(video_html, encoding="utf-8")
            vpage = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            vpage.goto(video_tmp.as_uri(), wait_until="load")
            vpage.evaluate("() => window.assetsReady")
            mp4_path = out / f"ai-wrapped-{payload['year']}-reel-9x16.mp4"
            total_frames = int(args.fps * 18.0)
            proc = subprocess.Popen(
                [
                    "ffmpeg", "-y", "-f", "image2pipe", "-vcodec", "mjpeg",
                    "-framerate", str(args.fps), "-i", "-",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(mp4_path),
                ],
                stdin=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            assert proc.stdin is not None
            for f in range(total_frames):
                t = f / args.fps
                b64 = vpage.evaluate(f"() => {{ window.renderFrame({t:.5f}); return document.getElementById('vid').toDataURL('image/jpeg', 0.93).split(',')[1]; }}")
                proc.stdin.write(base64.b64decode(b64))
                if (f + 1) % (args.fps * 3) == 0:
                    print(f"  rendered {f + 1}/{total_frames} frames...", flush=True)
            proc.stdin.close()
            err = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
            rc = proc.wait()
            vpage.close()
            video_tmp.unlink(missing_ok=True)
            if rc != 0:
                print(err[-1000:], file=sys.stderr)
                sys.exit(rc)
            print(f"OK video: {mp4_path} ({mp4_path.stat().st_size // 1024} KB)")
        browser.close()


if __name__ == "__main__":
    main()
