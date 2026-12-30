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
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

# The six first-party Casks use stable, three-part numeric release tags.
STABLE = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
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
    request = urllib.request.Request(url, headers=headers)
    if token:
        request.add_unredirected_header("Authorization", f"Bearer {token}")
    return request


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


def compute_url_sha256(url: str, *, expected_size: int) -> str:
    """Download a public release asset without the API request's credentials."""
    h = hashlib.sha256()
    received = 0
    with urllib.request.urlopen(_request(url), timeout=120, context=_ssl_context()) as resp:
        if resp.status != 200 or not resp.geturl().startswith("https://"):
            raise ValueError("Unexpected release download response")
        length = resp.getheader("Content-Length")
        while chunk := resp.read(1024 * 1024):
            h.update(chunk)
            received += len(chunk)
            if received > expected_size:
                raise ValueError("Release download exceeds its advertised size")
        if received != expected_size or (length is not None and received != int(length)):
            raise ValueError("Incomplete release download")
    return h.hexdigest()


def extract_asset_sha256(asset: dict[str, Any], sha_fetcher: Callable[[str], str]) -> str | None:
    digest = asset.get("digest")
    if digest is None or digest == "":
        result = sha_fetcher(asset["browser_download_url"])
    elif isinstance(digest, str) and digest.startswith("sha256:"):
        result = digest[len("sha256:") :]
    else:
        return None
    if isinstance(result, str) and re.fullmatch(r"[a-fA-F0-9]{64}", result):
        return result.lower()
    return None


def replace_cask(path: Path, original: str, updated: str) -> None:
    """Stage the whole file and recheck the original after fetching the release."""
    handle = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    staged = Path(handle.name)
    try:
        with handle:
            handle.write(updated.encode("utf-8"))
            os.fchmod(handle.fileno(), path.stat().st_mode & 0o777)
        if path.is_symlink() or path.read_bytes() != original.encode("utf-8"):
            raise ValueError("Cask changed during release check")
        os.replace(staged, path)
    finally:
        staged.unlink(missing_ok=True)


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
    sha_fetcher: Callable[[str], str] | None = None,
) -> dict[str, str]:
    raw = cask_path.read_text(encoding="utf-8")
    parsed = parse_cask(raw)
    token = cask_path.stem
    if not parsed:
        return {"cask": token, "status": "skipped", "reason": "unrecognized cask format"}

    def skip(reason: str) -> dict[str, str]:
        return {"cask": token, "status": "skipped", "reason": reason}

    version = STABLE.fullmatch(parsed["version"])
    if not version or parsed["tag_template"] != "v#{version}":
        return skip("unsupported version format")
    release = release_fetcher(parsed["owner"], parsed["repo"])
    if not isinstance(release, dict) or release.get("draft") or release.get("prerelease"):
        return skip("expected a public stable release")
    tag_name = release.get("tag_name")
    if not isinstance(tag_name, str) or not tag_name.startswith("v"):
        return skip("release missing expected version prefix")
    latest_version = tag_name[1:]
    latest = STABLE.fullmatch(latest_version)
    if not latest:
        return skip("unsupported release tag")
    if tuple(map(int, latest.groups())) < tuple(map(int, version.groups())):
        return skip("latest release is older than the pinned version")

    expected = parsed["asset_template"].replace("#{version}", latest_version)
    assets = release.get("assets")
    if not isinstance(assets, list):
        return skip("missing release assets")
    matches = [a for a in assets if isinstance(a, dict) and a.get("name") == expected]
    if len(matches) != 1:
        return skip(f"expected exactly one {expected} for {tag_name}")
    asset = matches[0]
    size = asset.get("size")
    if asset.get("state") != "uploaded" or type(size) is not int or size <= 0:
        return skip("release asset is incomplete")
    url = (
        f"https://github.com/{parsed['owner']}/{parsed['repo']}/releases/"
        f"download/{tag_name}/{expected}"
    )
    if asset.get("browser_download_url") != url:
        return skip("release URL differs from the Cask URL")

    def public_download(url: str) -> str:
        return compute_url_sha256(url, expected_size=size)

    new_sha = extract_asset_sha256(asset, sha_fetcher or public_download)
    if not new_sha:
        return skip("invalid release checksum")
    if parsed["version"] == latest_version:
        if parsed["sha256"] != new_sha:
            return skip("checksum changed for a published version, review required")
        return {"cask": token, "status": "up_to_date", "version": latest_version}

    updated = rewrite_cask(raw, latest_version, new_sha)
    if not dry_run:
        replace_cask(cask_path, raw, updated)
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
