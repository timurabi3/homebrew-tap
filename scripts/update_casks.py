#!/usr/bin/env python3
"""Auto-bump Homebrew Cask versions and SHA-256 digests from GitHub Releases."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

VERSION_RE = re.compile(r'^(\s*version\s+")([^"]+)("\s*)$', re.MULTILINE)
SHA_RE = re.compile(r'^(\s*sha256\s+")([0-9a-f]{64})("\s*)$', re.MULTILINE)
URL_RE = re.compile(
    r'^\s*url\s+"https://github\.com/([^/]+)/([^/]+)/releases/download/([^/]+)/([^"]+)"',
    re.MULTILINE,
)


def parse_cask(content: str) -> dict[str, str] | None:
    v_match = VERSION_RE.search(content)
    s_match = SHA_RE.search(content)
    u_match = URL_RE.search(content)
    if not (v_match and s_match and u_match):
        return None
    return {
        "version": v_match.group(2),
        "sha256": s_match.group(2),
        "owner": u_match.group(1),
        "repo": u_match.group(2),
        "tag_template": u_match.group(3),
        "asset_template": u_match.group(4),
    }


def _request(url: str, token: str | None = None, accept: str | None = None) -> urllib.request.Request:
    headers = {"User-Agent": "timurabi3-homebrew-tap-updater/1.0"}
    if accept:
        headers["Accept"] = accept
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return urllib.request.Request(url, headers=headers)


def _ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    if ctx.cert_store_stats().get("x509_ca", 0) == 0 and Path("/etc/ssl/cert.pem").exists():
        ctx.load_verify_locations(cafile="/etc/ssl/cert.pem")
    return ctx


def fetch_latest_release(owner: str, repo: str, token: str | None = None) -> dict[str, Any]:
    url = f"https://api.github.com/repos/{owner}/{repo}/releases/latest"
    req = _request(url, token=token, accept="application/vnd.github+json")
    with urllib.request.urlopen(req, timeout=30, context=_ssl_context()) as resp:
        return json.loads(resp.read().decode("utf-8"))


def compute_url_sha256(url: str, token: str | None = None) -> str:
    req = _request(url, token=token)
    h = hashlib.sha256()
    with urllib.request.urlopen(req, timeout=120, context=_ssl_context()) as resp:
        while True:
            chunk = resp.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def extract_asset_sha256(asset: dict[str, Any], sha_fetcher: Callable[[str], str]) -> str:
    digest = asset.get("digest") or ""
    if isinstance(digest, str) and digest.startswith("sha256:"):
        candidate = digest.split(":", 1)[1].strip().lower()
        if re.fullmatch(r"[0-9a-f]{64}", candidate):
            return candidate
    return sha_fetcher(asset["browser_download_url"]).lower()


def rewrite_cask(content: str, new_version: str, new_sha256: str) -> str:
    updated, v_count = VERSION_RE.subn(rf"\g<1>{new_version}\g<3>", content, count=1)
    if v_count != 1:
        raise ValueError("Failed to replace version line cleanly")
    updated, s_count = SHA_RE.subn(rf"\g<1>{new_sha256}\g<3>", updated, count=1)
    if s_count != 1:
        raise ValueError("Failed to replace sha256 line cleanly")
    return updated


def check_and_update_cask(
    cask_path: Path,
    *,
    dry_run: bool = False,
    release_fetcher: Callable[[str, str], dict[str, Any]],
    sha_fetcher: Callable[[str], str],
) -> dict[str, str]:
    raw = cask_path.read_text(encoding="utf-8")
    parsed = parse_cask(raw)
    token = cask_path.stem
    if not parsed:
        return {"cask": token, "status": "skipped", "reason": "unrecognized cask format"}

    release = release_fetcher(parsed["owner"], parsed["repo"])
    tag_name = str(release.get("tag_name") or "").strip()
    if not tag_name:
        return {"cask": token, "status": "skipped", "reason": "release missing tag_name"}

    latest_version = tag_name.lstrip("v")
    expected_asset = parsed["asset_template"].replace("#{version}", latest_version)

    assets = release.get("assets") or []
    matched = next((a for a in assets if a.get("name") == expected_asset), None)
    if not matched:
        return {
            "cask": token,
            "status": "skipped",
            "reason": f"asset {expected_asset} not found in release {tag_name}",
        }

    new_sha = extract_asset_sha256(matched, sha_fetcher)
    if parsed["version"] == latest_version and parsed["sha256"] == new_sha:
        return {
            "cask": token,
            "status": "up_to_date",
            "version": latest_version,
        }

    updated = rewrite_cask(raw, latest_version, new_sha)
    if not dry_run:
        cask_path.write_text(updated, encoding="utf-8")
    return {
        "cask": token,
        "status": "would_update" if dry_run else "updated",
        "from_version": parsed["version"],
        "to_version": latest_version,
        "sha256": new_sha,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Auto-bump Homebrew Casks from GitHub Releases")
    parser.add_argument("--casks-dir", default="Casks", help="Directory containing Cask .rb files")
    parser.add_argument("--dry-run", action="store_true", help="Check releases without writing files")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = parser.parse_args(argv)

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or None
    casks_dir = Path(args.casks_dir)
    results = []
    errors = 0

    for cask_path in sorted(casks_dir.glob("*.rb")):
        try:
            res = check_and_update_cask(
                cask_path,
                dry_run=args.dry_run,
                release_fetcher=lambda o, r: fetch_latest_release(o, r, token=token),
                sha_fetcher=lambda u: compute_url_sha256(u, token=token),
            )
            results.append(res)
        except (urllib.error.URLError, OSError, ValueError, KeyError) as exc:
            errors += 1
            results.append({"cask": cask_path.stem, "status": "error", "reason": str(exc)})

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            st = r["status"]
            if st in ("updated", "would_update"):
                print(f"{r['cask']}: {st} {r['from_version']} -> {r['to_version']} ({r['sha256'][:12]}...)")
            elif st == "up_to_date":
                print(f"{r['cask']}: up_to_date ({r['version']})")
            else:
                print(f"{r['cask']}: {st} ({r.get('reason', '')})")

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
