import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import ci_release

COMMIT = "d046824605c884f495f37713068f060ece750f92"
OPENWRT_COMMIT = "3ba977cd0d0f2e1e0ae835c467bbc6f7f8f7b9c5"


def make_release_dir(root, *, status="release", private=False, commit=COMMIT, run_id="48007086932"):
    release_dir = root / "release"
    release_dir.mkdir(parents=True, exist_ok=True)
    (release_dir / "build-info.json").write_text(json.dumps({
        "recipe_commit": commit,
        "workflow_run": run_id,
        "status": status,
        "wifi_profile": "factory-nvmem",
        "contains_private_calibration": private,
    }) + "\n")
    (release_dir / "sources.lock.json").write_text(json.dumps({
        "openwrt": {"release": "25.12.6", "commit": OPENWRT_COMMIT},
    }) + "\n")
    (release_dir / "README.md").write_text("# SL-3000 README\n\nDetails here.\n")
    (release_dir / "sha256sums").write_text("0" * 64 + "  README.md\n")
    return release_dir


class ReleaseMetadataTests(unittest.TestCase):
    def test_generates_cst_tag_title_and_notes_outside_artifact_dir(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            release_dir = make_release_dir(root)
            notes_out = root / "notes.md"
            gh_out = root / "github_output.txt"
            metadata = ci_release.build_metadata(
                release_dir,
                repo="qingmuhy744/Kwrt",
                commit=COMMIT,
                run_id="48007086932",
                run_number="18",
                timestamp="2026-12-08T07:15:00+00:00",
            )
            ci_release.write_outputs(release_dir, notes_out, metadata, github_output=gh_out)
            self.assertEqual(metadata["tag"], "sl3000-25.12.6-20261208-1515-d0468246")
            self.assertEqual(
                metadata["title"],
                "SL-3000 eMMC / OpenWrt 25.12.6 (2026-12-08 15:15 CST · d0468246 · #18)",
            )
            notes = notes_out.read_text()
            self.assertIn("`2026-12-08 15:15 CST`", notes)
            self.assertIn("`25.12.6` (`3ba977cd0d0f`)", notes)
            self.assertIn(f"https://github.com/qingmuhy744/Kwrt/commit/{COMMIT}", notes)
            self.assertIn("https://github.com/qingmuhy744/Kwrt/actions/runs/48007086932", notes)
            self.assertIn("# SL-3000 README", notes)
            self.assertEqual(
                gh_out.read_text().splitlines(),
                [
                    "tag=sl3000-25.12.6-20261208-1515-d0468246",
                    "title=SL-3000 eMMC / OpenWrt 25.12.6 (2026-12-08 15:15 CST · d0468246 · #18)",
                ],
            )

    def test_rejects_private_or_mismatched_artifacts_and_notes_inside_release_dir(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for label, kwargs in (
                ("private-status", {"status": "private-diagnostic", "private": True}),
                ("private-flag", {"status": "release", "private": True}),
                ("wrong-commit", {"commit": "a" * 40}),
                ("wrong-run-id", {"run_id": "999999"}),
            ):
                with self.subTest(case=label):
                    release_dir = make_release_dir(root / label, **kwargs)
                    with self.assertRaises(ValueError):
                        ci_release.build_metadata(
                            release_dir, "qingmuhy744/Kwrt", COMMIT, "48007086932", "18",
                            timestamp="2026-12-08T15:15:00+08:00",
                        )

            clean_dir = make_release_dir(root / "clean")
            metadata = ci_release.build_metadata(
                clean_dir, "qingmuhy744/Kwrt", COMMIT, "48007086932", "18",
                timestamp="2026-12-08T15:15:00+08:00",
            )
            with self.assertRaisesRegex(ValueError, "outside the artifact directory"):
                ci_release.write_outputs(clean_dir, clean_dir / "notes.md", metadata)

    def test_cli_entry_point_succeeds(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            release_dir = make_release_dir(root)
            notes_out = root / "release-notes.md"
            gh_out = root / "out.txt"
            result = subprocess.run(
                [
                    sys.executable, str(ROOT / "ci_release.py"), str(release_dir),
                    "--repo", "qingmuhy744/Kwrt",
                    "--commit", COMMIT,
                    "--run-id", "48007086932",
                    "--run-number", "18",
                    "--notes-out", str(notes_out),
                    "--github-output", str(gh_out),
                    "--timestamp", "2026-12-08T15:15:00+08:00",
                ],
                capture_output=True, text=True, check=True,
            )
            self.assertEqual(result.stdout, "")
            self.assertTrue(notes_out.is_file())
            self.assertIn("tag=sl3000-25.12.6-20261208-1515-d0468246", gh_out.read_text())


if __name__ == "__main__":
    unittest.main()
