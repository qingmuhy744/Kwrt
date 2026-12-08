#!/usr/bin/env python3
"""Generate verified GitHub Release tag, title, and notes for SL-3000 eMMC builds."""

import argparse
from datetime import datetime
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Shanghai")


def parse_timestamp(value):
    if value is None:
        return datetime.now(TZ)
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("Timestamp must include a timezone offset")
    return dt.astimezone(TZ)


def build_metadata(directory, repo, commit, run_id, run_number, timestamp=None):
    directory = Path(directory).resolve()
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ValueError("Unexpected repository identifier")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Release commit must be a full 40-character SHA")
    if not re.fullmatch(r"[1-9][0-9]*", str(run_id)):
        raise ValueError("Workflow run ID must be a positive integer")
    if not re.fullmatch(r"[1-9][0-9]*", str(run_number)):
        raise ValueError("Workflow run number must be a positive integer")

    for required in ("build-info.json", "sources.lock.json", "README.md", "sha256sums"):
        if not (directory / required).is_file():
            raise ValueError(f"Release directory is missing {required}")

    info = json.loads((directory / "build-info.json").read_text())
    if info.get("status") != "release" or info.get("contains_private_calibration") is not False:
        raise ValueError("Refusing to publish non-release or private-calibration artifacts")
    recorded_commit = info.get("recipe_commit", "")
    if re.fullmatch(r"[0-9a-f]{40}", recorded_commit) and recorded_commit != commit:
        raise ValueError("Release commit does not match build-info.json")
    recorded_run = str(info.get("workflow_run", ""))
    if re.fullmatch(r"[1-9][0-9]*", recorded_run) and recorded_run != str(run_id):
        raise ValueError("Workflow run ID does not match build-info.json")

    lock = json.loads((directory / "sources.lock.json").read_text())
    openwrt = lock.get("openwrt", {})
    release = openwrt.get("release", "")
    openwrt_commit = openwrt.get("commit", "")
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,2}(?:-[A-Za-z0-9.]+)?", release):
        raise ValueError("Invalid OpenWrt release version in sources.lock.json")
    if not re.fullmatch(r"[0-9a-f]{40}", openwrt_commit):
        raise ValueError("Invalid OpenWrt commit in sources.lock.json")

    when = parse_timestamp(timestamp)
    short_commit = commit[:8]
    short_openwrt = openwrt_commit[:12]
    tag = f"sl3000-{release}-{when:%Y%m%d-%H%M}-{short_commit}"
    title = f"SL-3000 eMMC / OpenWrt {release} ({when:%Y-%m-%d %H:%M} CST · {short_commit} · #{run_number})"
    readme = (directory / "README.md").read_text().strip()
    wifi_profile = info.get("wifi_profile", "factory-nvmem")
    notes = "\n".join([
        "## 构建信息",
        "",
        "| 项目 | 值 |",
        "| --- | --- |",
        f"| 构建时间 | `{when:%Y-%m-%d %H:%M} CST` |",
        f"| OpenWrt 基线 | `{release}` (`{short_openwrt}`) |",
        f"| 配方提交 | [`{short_commit}`](https://github.com/{repo}/commit/{commit}) |",
        f"| 构建任务 | [#{run_number}](https://github.com/{repo}/actions/runs/{run_id}) |",
        f"| 无线校准模式 | `{wifi_profile}`（不含私有校准） |",
        "",
        "下载附件后请先核验完整性：`sha256sum -c sha256sums`（macOS：`shasum -a 256 -c sha256sums`）。",
        "",
        "---",
        "",
        readme,
        "",
    ])
    return {"tag": tag, "title": title, "notes": notes}


def write_outputs(directory, notes_out, metadata, github_output=None):
    directory = Path(directory).resolve()
    notes_path = Path(notes_out).resolve()
    if directory == notes_path or directory in notes_path.parents:
        raise ValueError("Release notes file must be written outside the artifact directory")
    notes_path.parent.mkdir(parents=True, exist_ok=True)
    notes_path.write_text(metadata["notes"])
    if github_output is not None:
        if any("\n" in metadata[key] or "\r" in metadata[key] for key in ("tag", "title")):
            raise ValueError("Release tag and title must be single-line strings")
        with Path(github_output).open("a") as stream:
            stream.write(f"tag={metadata['tag']}\n")
            stream.write(f"title={metadata['title']}\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--run-number", required=True)
    parser.add_argument("--notes-out", required=True, type=Path)
    parser.add_argument("--github-output", type=Path)
    parser.add_argument("--timestamp")
    args = parser.parse_args()
    try:
        metadata = build_metadata(
            args.directory, args.repo, args.commit,
            args.run_id, args.run_number, timestamp=args.timestamp,
        )
        write_outputs(args.directory, args.notes_out, metadata, github_output=args.github_output)
    except (ValueError, KeyError, json.JSONDecodeError) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
