#!/usr/bin/env python3
"""Zero-dependency local (& optional SSH) AI token usage & circadian collector.

Outputs a strictly anonymized JSON summary containing NO hostnames, NO paths,
NO usernames, and NO conversation text — safe to feed into public Wrapped pages.
"""
import argparse
import datetime
import glob
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tarfile
from collections import defaultdict

# Default USD per 1M tokens: (input_uncached, cache_read, cache_write, output)
# Reference: public standard-context API rates (2026)
def get_model_price(model):
    s = (model or "").lower()
    if "fable" in s:
        if "5-2" in s or "5.2" in s:
            return (8.00, 0.20, 10.00, 40.00)
        if "5-1" in s or "5.1" in s:
            return (10.00, 0.25, 12.50, 50.00)
        return (10.00, 1.00, 12.50, 50.00)
    if "opus" in s:
        if "5-5" in s or "5.5" in s or "opus55" in s or "5-6" in s or "5.6" in s:
            return (4.00, 0.20, 5.00, 20.00)
        return (5.00, 0.50, 6.25, 25.00)
    if "sonnet" in s:
        if "5-5" in s or "5.5" in s or "5-6" in s or "5.6" in s:
            return (2.00, 0.10, 2.50, 10.00)
        if "sonnet-5" in s:
            return (2.00, 0.20, 2.50, 10.00)
        return (3.00, 0.30, 3.75, 15.00)
    if "haiku" in s:
        return (1.00, 0.10, 1.25, 5.00)
    if "astra" in s:
        if "6.2" in s or "6.3" in s:
            return (8.00, 0.40, 10.00, 40.00)
        return (10.00, 1.00, 12.50, 50.00)
    if "luna" in s:
        if "5.6" in s:
            return (0.20, 0.02, 0.25, 1.20)
        return (0.10, 0.01, 0.125, 0.50)
    if "terra" in s:
        if "6.1" in s:
            return (1.00, 0.05, 1.25, 5.00)
        return (2.00, 0.20, 2.50, 12.00)
    if "sol" in s:
        if "5.6" in s:
            return (5.00, 0.50, 6.25, 30.00)
        if "6.1" in s or "6.2" in s:
            return (2.00, 0.10, 2.50, 10.00)
        return (2.00, 0.20, 2.50, 10.00)
    if "gpt-5.6" in s or "gpt-5.5" in s:
        return (5.00, 0.50, 6.25, 30.00)
    if "gpt-5" in s or "codex" in s or "o3" in s or "o4" in s:
        return (2.50, 0.25, 3.125, 15.00)
    if "gpt-4o" in s:
        return (2.50, 1.25, 2.50, 10.00)
    if "gpt-6" in s:
        return (4.00, 0.20, 5.00, 20.00)
    if "gemini-4" in s or "gemini 4" in s:
        if "carbon" in s or "argon" in s:
            return (4.00, 0.20, 4.00, 20.00)
        if "hydrogen" in s:
            return (1.50, 0.075, 1.50, 7.50)
        return (3.00, 0.15, 3.00, 15.00)
    if "gemini" in s:
        if "pro" in s:
            return (2.00, 0.20, 2.00, 12.00)
        return (0.75, 0.075, 0.75, 3.75)
    if "deepseek" in s:
        return (0.30, 0.03, 0.30, 1.20)
    return (1.00, 0.10, 1.00, 5.00)


def norm_model(raw):
    s = (raw or "").lower()
    if "opus-5-5" in s or "opus-5.5" in s or "opus55" in s: return "Claude Opus 5.5"
    if "opus-4-7" in s or "opus-4.7" in s: return "Claude Opus 4.7"
    if "opus-4-6" in s or "opus-4.6" in s: return "Claude Opus 4.6"
    if "opus-4-8" in s or "opus-4.8" in s: return "Claude Opus 4.8"
    if "opus-5" in s: return "Claude Opus 5"
    if "sonnet-5-5" in s or "sonnet-5.5" in s: return "Claude Sonnet 5.5"
    if "sonnet-4-6" in s or "sonnet-4.6" in s: return "Claude Sonnet 4.6"
    if "sonnet-4-5" in s or "sonnet-4.5" in s: return "Claude Sonnet 4.5"
    if "fable-5-2" in s: return "Claude Fable 5.2"
    if "fable-5-1" in s: return "Claude Fable 5.1"
    if "fable-5" in s: return "Claude Fable 5"
    if "gpt-6.3-astra" in s: return "GPT-6.3 Astra"
    if "gpt-6.2-astra" in s: return "GPT-6.2 Astra"
    if "gpt-6-astra" in s or "gpt-6.0-astra" in s: return "GPT-6 Astra"
    if "gpt-6.2-sol" in s: return "GPT-6.2 Sol"
    if "gpt-6.1-sol" in s: return "GPT-6.1 Sol"
    if "gpt-5.6-sol" in s: return "GPT-5.6 Sol"
    if "gpt-5.5" in s: return "GPT-5.5"
    if "gpt-5.4" in s: return "GPT-5.4"
    if "gemini-4-neon" in s: return "Gemini 4 Neon"
    if "gemini-4-carbon" in s: return "Gemini 4 Carbon"
    if "gemini-4-hydrogen" in s: return "Gemini 4 Hydrogen"
    if "gemini-3.8-flash" in s: return "Gemini 3.8 Flash"
    if "gemini-3.1-pro" in s: return "Gemini 3.1 Pro"
    return raw or "unknown"


def calc_cost(model, inp, cr, cw, out):
    p_in, p_cr, p_cw, p_out = get_model_price(model)
    return (inp * p_in + cr * p_cr + cw * p_cw + out * p_out) / 1_000_000.0


def find_zstd():
    for cand in (shutil.which("zstd"), "/opt/homebrew/bin/zstd", "/usr/local/bin/zstd", "/usr/bin/zstd"):
        if cand and os.path.exists(cand):
            return cand
    return None


def parse_iso(ts, tz, year):
    if not ts or not isinstance(ts, str):
        return None
    try:
        s = ts.strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        dt_loc = dt.astimezone(tz)
        return dt_loc if dt_loc.year == year else None
    except Exception:
        return None


def parse_epoch(val, tz, year):
    if val is None:
        return None
    try:
        v = float(val)
        if v > 1e12:
            v /= 1000.0
        if v < 1e8:
            return None
        dt_loc = datetime.datetime.fromtimestamp(v, tz=tz)
        return dt_loc if dt_loc.year == year else None
    except Exception:
        return None


def empty_bucket():
    return {"total": 0, "input": 0, "cache_read": 0, "cache_write": 0, "output": 0, "calls": 0, "cost": 0.0}


class LocalCollector:
    def __init__(self, year, tz_offset_hours):
        self.year = year
        self.tz = datetime.timezone(datetime.timedelta(hours=tz_offset_hours))
        self.zstd = find_zstd()
        self.by_day = defaultdict(lambda: defaultdict(empty_bucket))
        self.by_model = defaultdict(empty_bucket)
        self.model_days = defaultdict(lambda: defaultdict(int))
        self.hourly_calls = [0] * 24
        self.hourly_tokens = [0] * 24
        self.day_times = defaultdict(list)  # day -> list of (hour_float, tokens)

    def record(self, tool, dt_loc, model, inp, cr, cw, out, calls=1, has_exact_hour=True):
        if dt_loc is None:
            return
        tot = inp + cr + cw + out
        if tot <= 0:
            return
        day = dt_loc.strftime("%Y-%m-%d")
        nm = norm_model(model)
        cost = calc_cost(model, inp, cr, cw, out)

        for dst in (self.by_day[day][tool], self.by_model[nm]):
            dst["total"] += tot
            dst["input"] += inp
            dst["cache_read"] += cr
            dst["cache_write"] += cw
            dst["output"] += out
            dst["calls"] += calls
            dst["cost"] += cost

        self.model_days[nm][day] += tot
        if has_exact_hour:
            h = dt_loc.hour
            self.hourly_calls[h] += calls
            self.hourly_tokens[h] += tot
            self.day_times[day].append((h + dt_loc.minute / 60.0, tot))

    def _parse_claude_stream(self, lines_iter, seen_msg, no_id):
        for line in lines_iter:
            if isinstance(line, bytes):
                if b'"usage"' not in line:
                    continue
                line = line.decode("utf-8", errors="ignore")
            elif '"usage"' not in line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            msg = obj.get("message")
            if not isinstance(msg, dict) or not isinstance(msg.get("usage"), dict):
                continue
            dt = parse_iso(obj.get("timestamp"), self.tz, self.year)
            if not dt:
                continue
            u = msg["usage"]
            inp = int(u.get("input_tokens") or 0)
            cr = int(u.get("cache_read_input_tokens") or 0)
            cw = int(u.get("cache_creation_input_tokens") or 0)
            out = int(u.get("output_tokens") or 0)
            tot = inp + cr + cw + out
            if tot <= 0:
                continue
            model = msg.get("model") or "claude-unknown"
            mid = msg.get("id") or obj.get("requestId")
            if mid:
                prev = seen_msg.get(mid)
                if prev is None or tot > prev[0] or (tot == prev[0] and out > prev[6]):
                    seen_msg[mid] = (tot, dt, model, inp, cr, cw, out)
            else:
                no_id.append((dt, model, inp, cr, cw, out))

    def _parse_codex_stream(self, lines_iter, seen_codex):
        prev_tot = None
        cur_model = ""
        for line in lines_iter:
            if isinstance(line, bytes):
                is_meta = b'"turn_context"' in line or b'"session_meta"' in line
                is_tc = b'"token_count"' in line
                if not is_meta and not is_tc:
                    continue
                line = line.decode("utf-8", errors="ignore")
            else:
                is_meta = '"turn_context"' in line or '"session_meta"' in line
                is_tc = '"token_count"' in line
                if not is_meta and not is_tc:
                    continue
            if is_meta and not is_tc:
                try:
                    p = json.loads(line).get("payload") or {}
                    if p.get("model"):
                        cur_model = p["model"]
                except Exception:
                    pass
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            p = obj.get("payload") or {}
            if p.get("type") != "token_count" or not isinstance(p.get("info"), dict):
                continue
            dt = parse_iso(obj.get("timestamp"), self.tz, self.year)
            if not dt:
                continue
            tu = p["info"].get("total_token_usage") or {}
            lu = p["info"].get("last_token_usage") or {}
            tot_all = int(tu.get("total_tokens") or 0)
            if prev_tot is not None and tot_all == prev_tot:
                continue
            prev_tot = tot_all
            l_in = int(lu.get("input_tokens") or 0)
            l_cr = int(lu.get("cached_input_tokens") or 0)
            l_cw = int(lu.get("cache_write_input_tokens") or 0)
            l_out = int(lu.get("output_tokens") or 0)
            l_tot = int(lu.get("total_tokens") or (l_in + l_out))
            if l_tot <= 0:
                continue
            # 5-tuple dedup removes Codex fork/resume history replays across files
            sig = (tot_all, l_tot, l_in, l_cr, l_out)
            if sig in seen_codex:
                continue
            seen_codex.add(sig)
            self.record("codex", dt, cur_model or "codex-unknown", max(0, l_in - l_cr), l_cr, l_cw, l_out, 1)

    def collect_all(self, extra_backups=None):
        home = os.path.expanduser("~")
        seen_claude, no_id_claude, seen_codex = {}, [], set()

        # 1. Optional .tar.zst backups first (chronologically earlier files win date assignment)
        for tar_path in (extra_backups or []):
            if not tar_path or not os.path.exists(tar_path) or not self.zstd:
                continue
            try:
                proc = subprocess.Popen([self.zstd, "-dc", tar_path], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
                with tarfile.open(fileobj=proc.stdout, mode="r|") as tf:
                    for mem in tf:
                        if not mem.isfile() or not mem.name.endswith(".jsonl"):
                            continue
                        if mem.name.startswith("codex/sessions/") or mem.name.startswith("codex/archived_sessions/"):
                            fobj = tf.extractfile(mem)
                            if fobj:
                                self._parse_codex_stream(fobj, seen_codex)
                        elif mem.name.startswith("claude/projects/"):
                            fobj = tf.extractfile(mem)
                            if fobj:
                                self._parse_claude_stream(fobj, seen_claude, no_id_claude)
                proc.wait()
            except Exception:
                pass

        # 2. Claude Code projects
        for fn in sorted(glob.glob(os.path.join(home, ".claude", "projects", "**", "*.jsonl"), recursive=True)):
            if "magpie-claude-work" in fn:
                continue
            try:
                with open(fn, "rb") as f:
                    self._parse_claude_stream(f, seen_claude, no_id_claude)
            except Exception:
                continue

        # 3. Codex sessions (.jsonl and .jsonl.zst)
        codex_files = []
        for base in (
            os.path.join(home, ".codex", "sessions"),
            os.path.join(home, ".codex", "archived_sessions"),
        ):
            if not os.path.exists(base):
                continue
            for r, _ds, fs in os.walk(base):
                for fn in fs:
                    if fn.endswith(".jsonl") or fn.endswith(".jsonl.zst"):
                        codex_files.append(os.path.join(r, fn))
        for fn in sorted(codex_files):
            try:
                if fn.endswith(".zst"):
                    if not self.zstd:
                        continue
                    proc = subprocess.Popen([self.zstd, "-dc", fn], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
                    try:
                        self._parse_codex_stream(proc.stdout, seen_codex)
                    finally:
                        if proc.stdout:
                            proc.stdout.close()
                        proc.wait()
                else:
                    with open(fn, "rb") as f:
                        self._parse_codex_stream(f, seen_codex)
            except Exception:
                continue

        # Flush Claude records & record earliest covered date
        claude_days = set()
        for _mid, (_tot, dt, model, inp, cr, cw, out) in seen_claude.items():
            self.record("claude_code", dt, model, inp, cr, cw, out, 1)
            claude_days.add(dt.strftime("%Y-%m-%d"))
        for dt, model, inp, cr, cw, out in no_id_claude:
            self.record("claude_code", dt, model, inp, cr, cw, out, 1)
            claude_days.add(dt.strftime("%Y-%m-%d"))

        # 4. TokenTracker queue backfill (cleaned Claude dates strictly earlier than raw logs + Cursor)
        earliest_claude = min(claude_days) if claude_days else "9999-99-99"
        qf = os.path.join(home, ".tokentracker", "tracker", "queue.jsonl")
        if os.path.exists(qf):
            dedup = {}
            try:
                with open(qf, "r", errors="ignore") as f:
                    for line in f:
                        try:
                            d = json.loads(line)
                        except Exception:
                            continue
                        if d.get("source") in ("claude", "cursor"):
                            dedup[(d.get("source"), d.get("model"), d.get("hour_start"))] = d
                for (src, model, hs), d in dedup.items():
                    dt = parse_iso(hs, self.tz, self.year)
                    if not dt:
                        continue
                    inp = int(d.get("input_tokens") or 0)
                    cr = int(d.get("cached_input_tokens") or 0)
                    cw = int(d.get("cache_creation_input_tokens") or 0)
                    out = int(d.get("output_tokens") or 0) + int(d.get("reasoning_output_tokens") or 0)
                    calls = max(1, int(d.get("conversation_count") or 1))
                    if src == "claude" and dt.strftime("%Y-%m-%d") < earliest_claude:
                        self.record("claude_code", dt, model, inp, cr, cw, out, calls)
                    elif src == "cursor":
                        self.record("cursor", dt, model, inp, cr, cw, out, calls)
            except Exception:
                pass

        # 5. Antigravity & Gemini CLI
        for pat in (
            os.path.join(home, ".gemini", "antigravity-cli", "brain", "*", ".system_generated", "logs", "transcript_full.jsonl"),
            os.path.join(home, ".gemini", "antigravity", "brain", "*", ".system_generated", "logs", "transcript_full.jsonl"),
        ):
            for fn in glob.glob(pat):
                try:
                    with open(fn, "r", errors="ignore") as f:
                        for line in f:
                            if '"input_tokens"' not in line and '"output_tokens"' not in line:
                                continue
                            obj = json.loads(line)
                            dt = parse_iso(obj.get("created_at"), self.tz, self.year)
                            if not dt:
                                continue
                            self.record(
                                "antigravity", dt, obj.get("model") or "gemini-4-neon",
                                int(obj.get("input_tokens") or 0),
                                int(obj.get("cache_read_tokens") or 0),
                                int(obj.get("cache_write_tokens") or 0),
                                int(obj.get("output_tokens") or 0), 1,
                            )
                except Exception:
                    continue

        for fn in glob.glob(os.path.join(home, ".gemini", "tmp", "*", "chats", "*.json")):
            try:
                d = json.load(open(fn, "r", errors="ignore"))
                for m in (d.get("messages") or []) if isinstance(d, dict) else []:
                    tok = m.get("tokens")
                    if not isinstance(tok, dict):
                        continue
                    dt = parse_iso(m.get("timestamp"), self.tz, self.year)
                    if not dt:
                        continue
                    inp_raw, cr = int(tok.get("input") or 0), int(tok.get("cached") or 0)
                    out = int(tok.get("output") or 0) + int(tok.get("thoughts") or 0)
                    self.record("gemini_cli", dt, m.get("model") or "gemini-cli", max(0, inp_raw - cr), cr, 0, out, 1)
            except Exception:
                continue

        # 6. Hermes (all active profiles, excluding pre-update snapshots)
        h_dbs = [
            os.path.join(home, ".hermes", "state.db"),
            *glob.glob(os.path.join(home, ".hermes", "profiles", "*", "state.db")),
        ]
        seen_h = set()
        for db in sorted(set(h_dbs)):
            if not os.path.exists(db) or "state-snapshots" in db:
                continue
            try:
                conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
                tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if "session_model_usage" in tables:
                    for sid, model, task, fs, ls, inp, cr, cw, out, calls in conn.execute(
                        "SELECT session_id, model, task, first_seen, last_seen, input_tokens, cache_read_tokens, cache_write_tokens, output_tokens, api_call_count FROM session_model_usage"
                    ):
                        key = (sid, model, task, round(float(fs or 0), 2), int(inp or 0), int(cr or 0), int(out or 0))
                        if key in seen_h:
                            continue
                        seen_h.add(key)
                        dt = parse_epoch(ls or fs, self.tz, self.year)
                        self.record("hermes", dt, model, int(inp or 0), int(cr or 0), int(cw or 0), int(out or 0), int(calls or 1), has_exact_hour=False)
                if "messages" in tables:
                    for (ts,) in conn.execute("SELECT timestamp FROM messages WHERE role='assistant' AND timestamp IS NOT NULL"):
                        dt = parse_epoch(ts, self.tz, self.year)
                        if dt:
                            self.hourly_calls[dt.hour] += 1
                            self.day_times[dt.strftime("%Y-%m-%d")].append((dt.hour + dt.minute / 60.0, 50000))
                conn.close()
            except Exception:
                continue

        # 7. OpenCode
        odb = os.path.join(home, ".local", "share", "opencode", "opencode.db")
        if os.path.exists(odb):
            try:
                conn = sqlite3.connect(f"file:{odb}?mode=ro", uri=True)
                for tc, raw in conn.execute("SELECT time_created, data FROM message WHERE data LIKE '%\"tokens\"%'"):
                    d = json.loads(raw)
                    tok = d.get("tokens")
                    if not isinstance(tok, dict):
                        continue
                    dt = parse_epoch(tc, self.tz, self.year)
                    cache = tok.get("cache") or {}
                    self.record(
                        "opencode", dt, d.get("modelID") or "opencode",
                        int(tok.get("input") or 0), int(cache.get("read") or 0), int(cache.get("write") or 0),
                        int(tok.get("output") or 0) + int(tok.get("reasoning") or 0), 1,
                    )
                conn.close()
            except Exception:
                pass

    def export_raw(self):
        return {
            "by_day": {d: dict(t) for d, t in self.by_day.items()},
            "by_model": dict(self.by_model),
            "model_days": {m: dict(dm) for m, dm in self.model_days.items()},
            "hourly_calls": self.hourly_calls,
            "hourly_tokens": self.hourly_tokens,
            "day_times": {d: v for d, v in self.day_times.items()},
        }


def fmt_hm(val):
    v = val % 24
    hh = int(v)
    mm = int(round((v - hh) * 60))
    if mm == 60:
        hh = (hh + 1) % 24
        mm = 0
    return f"{hh:02d}:{mm:02d}"


def merge_and_anonymize(raw_list, year):
    device_count = sum(1 for r in raw_list if any(r["by_day"].values()))
    days_map = defaultdict(lambda: {"t": 0, "c": 0.0, "o": 0, "cr": 0, "inp": 0, "cw": 0, "n": 0, "bt": defaultdict(int), "btc": defaultdict(float)})
    tools_sum = defaultdict(lambda: [0, 0.0])
    models_sum = defaultdict(empty_bucket)
    model_days = defaultdict(lambda: defaultdict(int))
    hourly_calls = [0] * 24
    hourly_tokens = [0] * 24
    day_times = defaultdict(list)

    for r in raw_list:
        for d, tools in r["by_day"].items():
            dd = days_map[d]
            for tool, b in tools.items():
                dd["t"] += b["total"]; dd["c"] += b["cost"]; dd["o"] += b["output"]
                dd["cr"] += b["cache_read"]; dd["inp"] += b["input"]; dd["cw"] += b["cache_write"]; dd["n"] += b["calls"]
                dd["bt"][tool] += b["total"]; dd["btc"][tool] += b["cost"]
                tools_sum[tool][0] += b["total"]; tools_sum[tool][1] += b["cost"]
        for m, b in r["by_model"].items():
            dst = models_sum[m]
            for k in ("total", "input", "cache_read", "cache_write", "output", "calls", "cost"):
                dst[k] += b[k]
        for m, dm in r["model_days"].items():
            for d, t in dm.items():
                model_days[m][d] += t
        for h in range(24):
            hourly_calls[h] += r["hourly_calls"][h]
            hourly_tokens[h] += r["hourly_tokens"][h]
        for d, arr in r["day_times"].items():
            day_times[d].extend(arr)

    # Full calendar year array
    cur, end = datetime.date(year, 1, 1), datetime.date(year, 12, 31)
    days_arr = []
    months = defaultdict(lambda: [0, 0.0, 0])
    max_streak, cur_streak, streak_end = 0, 0, ""
    while cur <= end:
        iso = cur.isoformat()
        dd = days_map.get(iso)
        if dd and dd["t"] > 0:
            top_tool = max(dd["bt"].items(), key=lambda x: x[1])[0]
            days_arr.append({
                "d": iso, "t": dd["t"], "c": round(dd["c"], 2), "o": dd["o"], "n": dd["n"],
                "tt": top_tool,
                "bt": {k: v for k, v in dd["bt"].items() if v > 0},
                "btc": {k: round(v, 2) for k, v in dd["btc"].items() if v > 0},
            })
            ym = iso[:7]
            months[ym][0] += dd["t"]; months[ym][1] += dd["c"]; months[ym][2] += 1
            cur_streak += 1
            if cur_streak > max_streak:
                max_streak, streak_end = cur_streak, iso
        else:
            days_arr.append({"d": iso, "t": 0, "c": 0, "o": 0, "n": 0, "tt": "", "bt": {}, "btc": {}})
            cur_streak = 0
        cur += datetime.timedelta(days=1)

    # Circadian rhythm
    starts, ends = [], []
    late_nights = {}
    for d, arr in day_times.items():
        if len(arr) >= 5:
            shifted = sorted((hf if hf >= 5 else hf + 24) for hf, _ in arr)
            starts.append(shifted[0]); ends.append(shifted[-1])
        ln = [(hf, t) for hf, t in arr if 0 <= hf < 5]
        if ln:
            late_nights[d] = (max(x[0] for x in ln), sum(x[1] for x in ln))

    top_models = []
    for m, b in sorted(models_sum.items(), key=lambda x: (-x[1]["total"], -x[1]["cost"]))[:12]:
        dm = model_days.get(m, {})
        ds = sorted(dm.keys())
        top_models.append({
            "name": m, "tokens": b["total"], "cost": round(b["cost"], 2), "output": b["output"],
            "first": ds[0] if ds else None, "last": ds[-1] if ds else None, "active_days": len(ds),
        })

    inp_all = sum(d["inp"] + d["cr"] + d["cw"] for d in days_map.values())
    cr_all = sum(d["cr"] for d in days_map.values())
    busiest = sorted([x for x in days_arr if x["t"] > 0], key=lambda x: -x["t"])[:5]

    return {
        "schema_version": "ai-wrapped-v1",
        "year": year,
        "device_count": max(1, device_count),
        "total_tokens": sum(x["t"] for x in days_arr),
        "total_cost_usd": round(sum(x["c"] for x in days_arr), 2),
        "total_output": sum(x["o"] for x in days_arr),
        "total_calls": sum(x["n"] for x in days_arr),
        "active_days": sum(1 for x in days_arr if x["t"] > 0),
        "cache_hit_pct": round((cr_all / inp_all * 100), 1) if inp_all else 0.0,
        "tools": sorted([{"id": k, "tokens": v[0], "cost": round(v[1], 2)} for k, v in tools_sum.items()], key=lambda x: -x["cost"]),
        "models": top_models,
        "months": [{"m": f"{year}-{i:02d}", "tokens": months[f"{year}-{i:02d}"][0], "cost": round(months[f"{year}-{i:02d}"][1], 2), "days": months[f"{year}-{i:02d}"][2]} for i in range(1, 13)],
        "rhythm": {
            "hourly_calls": hourly_calls,
            "hourly_tokens": hourly_tokens,
            "peak_hour": max(range(24), key=lambda h: hourly_calls[h]) if any(hourly_calls) else 15,
            "avg_start": fmt_hm(sum(starts) / len(starts)) if starts else "10:00",
            "avg_end": fmt_hm(sum(ends) / len(ends)) if ends else "23:00",
            "late_night_days": sum(1 for _, (_, t) in late_nights.items() if t >= 1_000_000),
            "top_late_nights": [{"day": d, "latest_time": fmt_hm(hf), "tokens": t} for d, (hf, t) in sorted(late_nights.items(), key=lambda x: -x[1][1])[:5]],
            "latest_stay_up": [{"day": d, "latest_time": fmt_hm(hf), "tokens": t} for d, (hf, t) in sorted([(d, v) for d, v in late_nights.items() if v[1] >= 10_000_000], key=lambda x: -x[1][0])[:5]],
            "busiest_days": [{"day": x["d"], "tokens": x["t"], "cost": x["c"], "tool": x["tt"]} for x in busiest],
            "longest_streak": {"days": max_streak, "end": streak_end},
        },
        "days": days_arr,
    }


def main():
    ap = argparse.ArgumentParser(description="Collect anonymized local/SSH AI token usage for AI Wrapped.")
    ap.add_argument("--year", type=int, default=2026)
    ap.add_argument("--tz", type=float, default=8.0, help="UTC offset in hours (default: +8)")
    ap.add_argument("--ssh", default="", help="Comma-separated SSH host aliases to aggregate (hostnames are NOT saved)")
    ap.add_argument("--extra-backup", action="append", default=[], help="Optional .tar.zst backup path(s)")
    ap.add_argument("--out", default="wrapped_data.json", help="Output anonymized JSON path")
    ap.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = ap.parse_args()

    if args.worker:
        col = LocalCollector(args.year, args.tz)
        col.collect_all(extra_backups=args.extra_backup)
        json.dump(col.export_raw(), sys.stdout, ensure_ascii=False)
        return

    raw_results = []
    # Local machine
    col = LocalCollector(args.year, args.tz)
    col.collect_all(extra_backups=args.extra_backup)
    raw_results.append(col.export_raw())

    # Optional remote SSH machines (stream this script over stdin; never save hostnames)
    hosts = [h.strip() for h in args.ssh.split(",") if h.strip()]
    if hosts:
        src_code = open(os.path.abspath(__file__), "rb").read()
        for h in hosts:
            try:
                out = subprocess.check_output(
                    ["ssh", "-o", "ConnectTimeout=8", "-o", "BatchMode=yes", h, f"python3 - --worker --year {args.year} --tz {args.tz}"],
                    input=src_code,
                    stderr=subprocess.DEVNULL,
                )
                raw_results.append(json.loads(out.decode("utf-8")))
            except Exception as e:
                print(f"[warn] skipped remote host: {e}", file=sys.stderr)

    summary = merge_and_anonymize(raw_results, args.year)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, separators=(",", ":"))
    print(f"OK -> {args.out} | {summary['total_tokens']/1e9:.2f}B tokens | ${summary['total_cost_usd']:,.2f} | {summary['active_days']} days | {summary['device_count']} device(s)")


if __name__ == "__main__":
    main()
