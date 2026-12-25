"""Unit tests for scripts/update_casks.py."""

import tempfile
import unittest
from pathlib import Path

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
                            "browser_download_url": "https://example.invalid/dmg",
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
                            "browser_download_url": "https://example.invalid/dmg",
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
            cask.write_text(original, encoding="utf-8")
            new_sha = "a" * 64

            res = check_and_update_cask(
                cask,
                release_fetcher=lambda _o, _r: {
                    "tag_name": "v6.1.0",
                    "assets": [
                        {
                            "name": "SpeedBar.dmg",
                            "browser_download_url": "https://example.invalid/SpeedBar.dmg",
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


if __name__ == "__main__":
    unittest.main()
