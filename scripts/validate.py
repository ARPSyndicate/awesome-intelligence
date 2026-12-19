#!/usr/bin/env python3
"""Validate intel.json and (optionally) that README.md is in sync.

Usage:
  python3 scripts/validate.py                     # schema + README sync check
  python3 scripts/validate.py --check-links URLS  # also HEAD-check URLS (space/comma separated)
  python3 scripts/validate.py --check-links=all   # HEAD-check every entry (slow)
  python3 scripts/validate.py --regenerate        # rewrite README.md from intel.json
  python3 scripts/validate.py --diff BASE_REF     # link-check only entries new vs BASE_REF

Exit status is non-zero on any validation error.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import pathlib
import re
import socket
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
INTEL = ROOT / "intel.json"
README = ROOT / "README.md"
GENERATE = ROOT / "generate.py"

REQUIRED_KEYS = ("title", "link", "description", "region", "tags")
KNOWN_TAGS = {
    "clearweb", "identity", "threat", "conflict", "asset", "darkweb",
    "artificial-intelligence", "research", "natural", "aerial", "marine",
    "privacy",
}
MAX_DESC = 1500  # hard cap to catch spam; CONTRIBUTING.md asks new entries to stay under ~300
UA = "Mozilla/5.0 (compatible; awesome-intelligence-validator)"


def norm_link(u: str) -> str:
    return (u or "").strip().rstrip("/").lower()


def load_intel() -> list[dict]:
    try:
        data = json.loads(INTEL.read_text(encoding="utf-8"))
    except FileNotFoundError:
        die(f"intel.json not found at {INTEL}")
    except json.JSONDecodeError as e:
        die(f"intel.json is not valid JSON: {e}")
    if not isinstance(data, list):
        die("intel.json must be a top-level list of objects")
    return data


def die(msg: str) -> None:
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(2)


def check_schema(entries: list[dict]) -> list[str]:
    errs: list[str] = []
    seen_links: dict[str, int] = {}
    seen_titles: dict[str, int] = {}
    for i, e in enumerate(entries):
        where = f"entry[{i}]"
        if not isinstance(e, dict):
            errs.append(f"{where}: not an object")
            continue
        for k in REQUIRED_KEYS:
            if k not in e:
                errs.append(f"{where}: missing required key '{k}'")
        for k in REQUIRED_KEYS:
            if k in e and not isinstance(e[k], str):
                errs.append(f"{where} ({e.get('title','?')}): key '{k}' must be a string")
        title = e.get("title", "")
        link = e.get("link", "")
        desc = e.get("description", "")
        region = e.get("region", "")
        tags = e.get("tags", "")
        if not title.strip():
            errs.append(f"{where}: empty title")
        if not desc.strip():
            errs.append(f"{where} ({title}): empty description")
        if len(desc) > MAX_DESC:
            errs.append(f"{where} ({title}): description is {len(desc)} chars (>{MAX_DESC})")
        if not region.strip():
            errs.append(f"{where} ({title}): empty region")
        if link:
            try:
                u = urllib.parse.urlparse(link)
                if u.scheme not in ("http", "https") or not u.netloc:
                    errs.append(f"{where} ({title}): link not a valid http(s) URL: {link!r}")
            except Exception:
                errs.append(f"{where} ({title}): unparseable link: {link!r}")
        if tags:
            tokens = [t for t in tags.split(",")]
            for t in tokens:
                if t != t.strip() or not t.strip():
                    errs.append(f"{where} ({title}): tag token {t!r} has whitespace or is empty; use 'a,b,c'")
                elif re.search(r"\s", t):
                    errs.append(f"{where} ({title}): tag token {t!r} has whitespace")
        # dedup checks
        key = norm_link(link)
        if key:
            if key in seen_links:
                errs.append(f"{where} ({title}): duplicate link {link!r} (first at entry[{seen_links[key]}])")
            else:
                seen_links[key] = i
        t = title.strip().lower()
        if t:
            if t in seen_titles:
                errs.append(f"{where} ({title}): duplicate title (first at entry[{seen_titles[t]}])")
            else:
                seen_titles[t] = i
        soc = e.get("social", [])
        if not isinstance(soc, list):
            errs.append(f"{where} ({title}): 'social' must be a list if present")
        else:
            for j, s in enumerate(soc):
                if not isinstance(s, str) or not s.startswith(("http://", "https://")):
                    errs.append(f"{where} ({title}): social[{j}] must be http(s) URL")
    return errs


def head_or_get(url: str, timeout: int = 10) -> tuple[int, str]:
    """Return (status, note). 0 status + note for failures."""
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, ""
    except urllib.error.HTTPError as e:
        # Some servers refuse HEAD; fall back to GET
        if e.code in (403, 405, 400, 501):
            try:
                req2 = urllib.request.Request(url, headers={"User-Agent": UA})
                with urllib.request.urlopen(req2, timeout=timeout + 5) as r:
                    return r.status, "via GET"
            except Exception as e2:
                return 0, f"{type(e2).__name__}: {e2}"
        return e.code, ""
    except Exception as e:
        return 0, f"{type(e).__name__}: {e}"


def check_links(urls: list[str]) -> list[str]:
    errs: list[str] = []
    socket.setdefaulttimeout(12)
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        for url, (status, note) in zip(urls, pool.map(head_or_get, urls)):
            if not (200 <= status < 400):
                extra = f" [{note}]" if note else ""
                errs.append(f"link unreachable [{status}] {url}{extra}")
    return errs


def added_links_vs(ref: str) -> list[str]:
    """Return links present in current intel.json but not in intel.json@ref."""
    try:
        base_raw = subprocess.check_output(
            ["git", "show", f"{ref}:intel.json"], cwd=ROOT
        )
        base = json.loads(base_raw)
    except Exception as e:
        die(f"could not read intel.json at {ref}: {e}")
    base_links = {norm_link(e.get("link", "")) for e in base}
    head = load_intel()
    out: list[str] = []
    for e in head:
        if norm_link(e.get("link", "")) not in base_links:
            out.append(e["link"])
    return out


def regenerate() -> None:
    subprocess.check_call([sys.executable, str(GENERATE), str(INTEL), str(README)], cwd=ROOT)


def readme_in_sync() -> list[str]:
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as tmp:
        tmp_path = tmp.name
    try:
        subprocess.check_call(
            [sys.executable, str(GENERATE), str(INTEL), tmp_path], cwd=ROOT,
        )
        want = pathlib.Path(tmp_path).read_text(encoding="utf-8")
    finally:
        pathlib.Path(tmp_path).unlink(missing_ok=True)
    have = README.read_text(encoding="utf-8")
    if have.rstrip() == want.rstrip():
        return []
    return [
        "README.md is out of sync with intel.json; run "
        "`python3 scripts/validate.py --regenerate` and commit the result."
    ]


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--check-links", default="", metavar="URLS|all",
                   help="HEAD-check the given URLs (comma or space separated), or 'all'.")
    p.add_argument("--diff", default="", metavar="BASE_REF",
                   help="Only HEAD-check links new in intel.json vs BASE_REF.")
    p.add_argument("--regenerate", action="store_true",
                   help="Rewrite README.md from intel.json and exit.")
    p.add_argument("--no-readme-check", action="store_true",
                   help="Skip the README/intel.json sync check.")
    args = p.parse_args(argv)

    if args.regenerate:
        regenerate()
        print(f"regenerated {README}")
        return 0

    entries = load_intel()

    errs: list[str] = []
    errs += check_schema(entries)

    if args.diff:
        to_check = added_links_vs(args.diff)
        if to_check:
            print(f"link-checking {len(to_check)} new links vs {args.diff}...")
            errs += check_links(to_check)
    elif args.check_links:
        if args.check_links == "all":
            to_check = [e["link"] for e in entries if e.get("link")]
            print(f"link-checking all {len(to_check)} entries...")
        else:
            to_check = re.split(r"[\s,]+", args.check_links.strip())
            to_check = [u for u in to_check if u]
        errs += check_links(to_check)

    if not args.no_readme_check:
        errs += readme_in_sync()

    if errs:
        for e in errs:
            print(f"error: {e}", file=sys.stderr)
        print(f"\n{len(errs)} issue(s) found.", file=sys.stderr)
        return 1
    print(f"ok: {len(entries)} entries pass validation.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
