"""Detect upstream changes and update pinned commits for scheduled builds."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import build
import yaml


def fetch_head(repository: str, branch: str | None = None) -> str:
    owner_repo = repository.removeprefix("https://github.com/")
    ref = urllib.parse.quote(branch or "HEAD", safe="")
    request = urllib.request.Request(
        f"https://api.github.com/repos/{owner_repo}/commits/{ref}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "SharpCollection",
            **({"Authorization": f"Bearer {token}"} if (token := os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN")) else {}),
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.load(response)
    except (OSError, ValueError) as error:
        raise build.BuildError(f"cannot read {repository} {branch or 'HEAD'}: {error}") from error
    sha = data.get("sha") if isinstance(data, dict) else None
    if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-fA-F]{40}", sha):
        raise build.BuildError(f"{repository} {branch or 'HEAD'} did not return a commit SHA")
    return sha.lower()


def detect(tools: list[build.Tool], fetch=fetch_head) -> dict[str, str]:
    tracked = [tool for tool in tools if tool.enabled and tool.track]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        futures = {
            tool.name: executor.submit(fetch, tool.repository, tool.branch)
            for tool in tracked
        }
        return {
            tool.name: head
            for tool in tracked
            if (head := futures[tool.name].result()) != tool.ref
        }


def matrix(changes: dict[str, str]) -> dict:
    return {"include": [{"name": name, "ref": ref} for name, ref in sorted(changes.items())]}


def read_changes(path: Path) -> dict[str, str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("changes"), dict):
        raise build.BuildError(f"{path}: expected a changes mapping")
    changes = data["changes"]
    for name, ref in changes.items():
        if not isinstance(name, str) or not build.NAME_RE.fullmatch(name):
            raise build.BuildError(f"{path}: invalid tool name {name!r}")
        if not isinstance(ref, str) or not build.REF_RE.fullmatch(ref):
            raise build.BuildError(f"{path}: invalid commit for {name!r}")
    return {name: ref.lower() for name, ref in changes.items()}


def apply_changes(config: Path, changes: dict[str, str]) -> None:
    if not changes:
        return
    data = yaml.safe_load(config.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("tools"), list):
        raise build.BuildError(f"{config}: invalid catalog")
    tools = {tool.name: tool for tool in build.parse_config(data)}
    for name, ref in changes.items():
        if name not in tools or not tools[name].enabled or not tools[name].track:
            raise build.BuildError(f"{name!r} is not a tracked tool")
        if not isinstance(ref, str) or not build.REF_RE.fullmatch(ref):
            raise build.BuildError(f"{name!r} has an invalid commit")
    for entry in data["tools"]:
        if entry["name"] in changes:
            entry["ref"] = changes[entry["name"]].lower()
    build.parse_config(data)
    config.write_text(yaml.safe_dump(data, sort_keys=False, width=120), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=build.DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        tools = build.load_config(args.config)
        changes = detect(tools)
        args.output.write_text(json.dumps({"changes": changes}, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(matrix(changes), separators=(",", ":")))
        return 0
    except (build.BuildError, OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
