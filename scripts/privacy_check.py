#!/usr/bin/env python3
"""Scan a generated AI Wrapped HTML file for accidental privacy leaks or external CDNs."""
import argparse
import getpass
import re
import sys

DEFAULT_CHECKS = {
    "local_paths": r"/Users/|/home/|/root/|/opt/|/srv/|C:\\\\",
    "ip_address": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
    "email": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
    "external_urls": r"https?://[^\s\"'<>)]+",
}


def main():
    ap = argparse.ArgumentParser(description="Verify an AI Wrapped HTML file has no privacy leaks or external CDNs.")
    ap.add_argument("html_file", help="Path to HTML file to audit")
    ap.add_argument("--forbid", default="", help="Comma-separated extra forbidden strings (e.g. company/device names)")
    ap.add_argument("--allow-url", action="append", default=["w3.org/2000/svg"], help="URL substring allowlist")
    args = ap.parse_args()

    raw = open(args.html_file, "r", encoding="utf-8").read()
    # Strip embedded data:image blobs so random base64 text doesn't trigger false positives
    text = re.sub(r'["\']data:image/[^"\']+["\']', '"<IMG>"', raw)

    failures = []
    # Automatically forbid current OS username
    user = getpass.getuser()
    forbids = [x.strip() for x in args.forbid.split(",") if x.strip()]
    if user and len(user) >= 4:
        forbids.append(user)

    for cat, pat in DEFAULT_CHECKS.items():
        hits = sorted(set(re.findall(pat, text, re.I)))
        if cat == "external_urls":
            hits = [h for h in hits if not any(ok in h for ok in args.allow_url)]
        if hits:
            failures.append((cat, hits[:10]))

    for kw in sorted(set(forbids)):
        hits = re.findall(re.escape(kw), text, re.I)
        if hits:
            failures.append((f"forbidden:{kw}", [f"{len(hits)} hit(s)"]))

    if failures:
        print("PRIVACY CHECK FAILED:")
        for k, v in failures:
            print(f"  - {k}: {v}")
        sys.exit(1)

    print(f"PRIVACY CHECK PASSED: {args.html_file} (zero leaks, zero unapproved external URLs)")


if __name__ == "__main__":
    main()
