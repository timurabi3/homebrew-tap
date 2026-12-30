"""Unit tests for scripts/update_casks.py."""

import hashlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import update_casks as updater

from scripts.update_casks import check_and_update_cask, parse_cask

CASKS_DIR = Path(__file__).resolve().parent.parent / "Casks"


class UpdateCasksTests(unittest.TestCase):
    def test_all_real_casks_parse_cleanly(self):
        casks = sorted(CASKS_DIR.glob("*.rb"))
        self.assertGreaterEqual(len(casks), 6)
        for p in casks:
            parsed = parse_cask(p.read_text(encoding="utf-8"))
            self.assertIsNotNone(parsed, f"Failed to parse {p.name}")
            self.assertEqual(parsed["owner"], "timurabi3")
            self.assertEqual(len(parsed["sha256"]), 64)

    def test_up_to_date_is_noop(self):
        with tempfile.TemporaryDirectory() as td:
            cask = Path(td) / "ayra-pet.rb"
            original = (CASKS_DIR / "ayra-pet.rb").read_text(encoding="utf-8")
            cask.write_text(original, encoding="utf-8")
            parsed = parse_cask(original)

            res = check_and_update_cask(
                cask,
                release_fetcher=lambda _o, _r: {
                    "tag_name": f"v{parsed['version']}",
                    "assets": [
                        {
                            "name": f"AyraPet-v{parsed['version']}-macOS.dmg",
                            "digest": f"sha256:{parsed['sha256']}",
                            "state": "uploaded",
                            "size": 20,
                            "browser_download_url": (
                                "https://github.com/timurabi3/ayra-pet/releases/download/"
                                f"v{parsed['version']}/AyraPet-v{parsed['version']}-macOS.dmg"
                            ),
                        }
                    ],
                },
                sha_fetcher=lambda _u: self.fail("should use GitHub asset digest"),
            )
            self.assertEqual(res["status"], "up_to_date")
            self.assertEqual(cask.read_text(encoding="utf-8"), original)

    def test_bumps_version_and_sha_for_newer_release(self):
        with tempfile.TemporaryDirectory() as td:
            cask = Path(td) / "ayra-pet.rb"
            original = (CASKS_DIR / "ayra-pet.rb").read_text(encoding="utf-8")
            # Keep the source version older than the fixture even after future releases.
            original = updater.rewrite_cask(original, "1.2.9", "b" * 64)
            cask.write_text(original, encoding="utf-8")
            new_sha = "f" * 64

            res = check_and_update_cask(
                cask,
                release_fetcher=lambda _o, _r: {
                    "tag_name": "v1.3.0",
                    "assets": [
                        {
                            "name": "AyraPet-v1.3.0-macOS.dmg",
                            "digest": f"sha256:{new_sha}",
                            "state": "uploaded",
                            "size": 20,
                            "browser_download_url": (
                                "https://github.com/timurabi3/ayra-pet/releases/download/"
                                "v1.3.0/AyraPet-v1.3.0-macOS.dmg"
                            ),
                        }
                    ],
                },
                sha_fetcher=lambda _u: self.fail("should use GitHub asset digest"),
            )
            self.assertEqual(res["status"], "updated")
            self.assertEqual(res["to_version"], "1.3.0")
            updated = cask.read_text(encoding="utf-8")
            self.assertIn('version "1.3.0"', updated)
            self.assertIn(f'sha256 "{new_sha}"', updated)

    def test_falls_back_to_download_hash_when_digest_absent(self):
        with tempfile.TemporaryDirectory() as td:
            cask = Path(td) / "speedbar.rb"
            original = (CASKS_DIR / "speedbar.rb").read_text(encoding="utf-8")
            original = updater.rewrite_cask(original, "6.0.0", "b" * 64)
            cask.write_text(original, encoding="utf-8")
            new_sha = "a" * 64

            res = check_and_update_cask(
                cask,
                release_fetcher=lambda _o, _r: {
                    "tag_name": "v6.1.0",
                    "assets": [
                        {
                            "name": "SpeedBar.dmg",
                            "state": "uploaded",
                            "size": 20,
                            "browser_download_url": (
                                "https://github.com/timurabi3/speedbar-macos-menubar-speedtest/"
                                "releases/download/v6.1.0/SpeedBar.dmg"
                            ),
                        }
                    ],
                },
                sha_fetcher=lambda _u: new_sha,
            )
            self.assertEqual(res["status"], "updated")
            self.assertEqual(res["to_version"], "6.1.0")
            self.assertIn(f'sha256 "{new_sha}"', cask.read_text(encoding="utf-8"))

    def test_skips_safely_when_expected_asset_missing(self):
        with tempfile.TemporaryDirectory() as td:
            cask = Path(td) / "signmyipa.rb"
            original = (CASKS_DIR / "signmyipa.rb").read_text(encoding="utf-8")
            cask.write_text(original, encoding="utf-8")

            res = check_and_update_cask(
                cask,
                release_fetcher=lambda _o, _r: {
                    "tag_name": "v2.0.0",
                    "assets": [{"name": "unrelated.txt"}],
                },
                sha_fetcher=lambda _u: self.fail("should not download"),
            )
            self.assertEqual(res["status"], "skipped")
            self.assertEqual(cask.read_text(encoding="utf-8"), original)


class ReleaseChecks(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.cask = Path(temporary.name) / "speedbar.rb"
        self.original = updater.rewrite_cask(
            (CASKS_DIR / "speedbar.rb").read_text(encoding="utf-8"), "6.9.9", "a" * 64
        )
        self.cask.write_text(self.original, encoding="utf-8")

    @staticmethod
    def release(tag="v6.10.0"):
        return {
            "tag_name": tag,
            "assets": [{
                "name": "SpeedBar.dmg",
                "state": "uploaded",
                "size": 20,
                "digest": "sha256:" + "b" * 64,
                "browser_download_url": (
                    "https://github.com/timurabi3/speedbar-macos-menubar-speedtest/"
                    f"releases/download/{tag}/SpeedBar.dmg"
                ),
            }],
        }

    def check(self, release, dry_run=False, fetch=None):
        return check_and_update_cask(
            self.cask,
            dry_run=dry_run,
            release_fetcher=lambda *_: release,
            sha_fetcher=fetch or (lambda _: self.fail("unexpected download")),
        )

    def assert_rejected(self, release):
        self.cask.write_text(self.original, encoding="utf-8")
        self.assertEqual(self.check(release)["status"], "skipped")
        self.assertEqual(self.cask.read_text(encoding="utf-8"), self.original)

    def test_never_downgrades(self):
        self.assert_rejected(self.release("v6.9.8"))

    def test_never_repins_a_changed_digest_at_the_same_version(self):
        self.assert_rejected(self.release("v6.9.9"))

    def test_only_final_numeric_version_tags(self):
        for tag in ("vv6.10.0", "v6.10.0-rc.2", "6.10.0", "v06.10.0", "v6.10", "v6.10.0 "):
            with self.subTest(tag=tag):
                self.assert_rejected(self.release(tag))
        for flag in ("prerelease", "draft"):
            with self.subTest(flag=flag):
                self.assert_rejected(dict(self.release(), **{flag: True}))

    def test_requires_one_complete_matching_asset(self):
        release = self.release()
        release["assets"] *= 2
        self.assert_rejected(release)
        for key, value in (("state", "starter"), ("size", 0), ("digest", "sha256:abc"),
                           ("browser_download_url", "https://example.invalid/other.dmg")):
            with self.subTest(key=key):
                release = self.release()
                release["assets"][0][key] = value
                self.assert_rejected(release)

    def test_numeric_version_order_and_no_write_during_preview(self):
        self.assertEqual(self.check(self.release(), dry_run=True)["status"], "would_update")
        self.assertEqual(self.cask.read_text(encoding="utf-8"), self.original)
        result = self.check(self.release())
        self.assertEqual(result["status"], "updated")
        self.assertEqual(result["to_version"], "6.10.0")
        self.assertEqual(self.check(self.release())["status"], "up_to_date")

    def test_a_concurrent_edit_wins(self):
        def edit(*_):
            self.cask.write_text("# local edit\n" + self.original, encoding="utf-8")
            return self.release()
        with self.assertRaisesRegex(ValueError, "changed"):
            check_and_update_cask(self.cask, release_fetcher=edit, sha_fetcher=self.fail)
        self.assertEqual(self.cask.read_text(encoding="utf-8"), "# local edit\n" + self.original)

    def test_preserves_original_if_replacement_fails(self):
        with mock.patch("os.replace", side_effect=OSError("test failure")):
            with self.assertRaises(OSError):
                self.check(self.release())
        self.assertEqual(self.cask.read_text(encoding="utf-8"), self.original)
        self.assertEqual([self.cask], list(self.cask.parent.iterdir()))

    def test_api_authorization_stays_on_first_request(self):
        request = updater._request("https://api.github.com/", token="test fixture")
        self.assertTrue(request.has_header("Authorization"))
        self.assertNotIn("Authorization", request.headers)

    def test_the_public_download_uses_no_api_credentials(self):
        release = self.release()
        release["assets"][0]["digest"] = None
        with (
            mock.patch.dict(os.environ, {"GITHUB_TOKEN": "test fixture"}, clear=True),
            mock.patch.object(updater, "fetch_latest_release", return_value=release),
            mock.patch.object(updater, "compute_url_sha256", return_value="b" * 64) as download,
            mock.patch("sys.stdout", new_callable=io.StringIO),
        ):
            self.assertEqual(updater.main(["--casks-dir", str(self.cask.parent), "--dry-run"]), 0)
        download.assert_called_once_with(
            release["assets"][0]["browser_download_url"], expected_size=20
        )


    def test_hash_download_checks_the_advertised_size_and_response(self):
        for status, url, length, size in [
            (206, "https://example.invalid", "3", 3),
            (200, "http://example.invalid", "3", 3),
            (200, "https://example.invalid", "15", 3),
            (200, "https://example.invalid", None, 15),
            (200, "https://example.invalid", "3", 4),
        ]:
            with self.subTest(status=status, url=url, length=length, size=size):
                response = mock.MagicMock()
                response.status = status
                response.geturl.return_value = url
                response.getheader.return_value = length
                response.read.side_effect = [b"abc", b""]
                with mock.patch("urllib.request.urlopen") as opener:
                    opener.return_value.__enter__.return_value = response
                    with self.assertRaises(ValueError):
                        updater.compute_url_sha256("https://example.invalid", expected_size=size)

    def test_accepts_a_full_chunked_download(self):
        response = mock.MagicMock()
        response.status = 200
        response.geturl.return_value = "https://example.invalid"
        response.getheader.return_value = None
        response.read.side_effect = [b"a", b"bc", b""]
        with mock.patch("urllib.request.urlopen") as opener:
            opener.return_value.__enter__.return_value = response
            self.assertEqual(
                updater.compute_url_sha256("https://example.invalid", expected_size=3),
                hashlib.sha256(b"abc").hexdigest(),
            )
            request = opener.call_args.args[0]
            self.assertFalse(request.has_header("Authorization"))

    def test_invalid_fallback_result_cannot_replace_the_pin(self):
        release = self.release()
        release["assets"][0].pop("digest")
        self.assertEqual(self.check(release, fetch=lambda _: "bad")["status"], "skipped")
        self.assertEqual(self.cask.read_text(encoding="utf-8"), self.original)

    def test_preserves_permissions_and_avoids_file_rewrite_on_noop(self):
        self.cask.chmod(0o640)
        self.check(self.release())
        before = self.cask.stat()
        self.assertEqual(before.st_mode & 0o777, 0o640)
        self.check(self.release())
        after = self.cask.stat()
        self.assertEqual((before.st_ino, before.st_mtime_ns), (after.st_ino, after.st_mtime_ns))


if __name__ == "__main__":
    unittest.main()
