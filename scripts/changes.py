"""Select the tools to build and update pinned commits for scheduled builds."""

from __future__ import annotations

import argparse
import concurrent.futures
import dataclasses
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import build
import yaml


def api(path: str, accept: str = "application/vnd.github+json") -> bytes:
    headers = {"Accept": accept, "User-Agent": "SharpCollection"}
    if token := os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(f"https://api.github.com/{path}", headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def api_json(path: str) -> Any:
    return json.loads(api(path))


def fetch_head(repository: str, branch: str | None = None) -> str:
    owner_repo = repository.removeprefix("https://github.com/")
    ref = urllib.parse.quote(branch or "HEAD", safe="")
    try:
        data = api_json(f"repos/{owner_repo}/commits/{ref}")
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
        changes = {}
        failures = 0
        for tool in tracked:
            try:
                head = futures[tool.name].result()
            except build.BuildError as error:
                failures += 1
                build.log(f"::warning::Skipping {tool.name}: {error}")
                continue
            if head != tool.ref:
                changes[tool.name] = head
    if tracked and failures == len(tracked):
        raise build.BuildError("could not read any tracked upstream repository")
    return changes


def last_pushed_config(repository: str) -> list[build.Tool] | None:
    """Return the config of the last fully successful push run, or None if there is none to compare.

    Failed and cancelled runs are ignored, so the next push builds their tools again.
    """
    runs = api_json(
        f"repos/{repository}/actions/workflows/build.yaml/runs"
        "?branch=main&event=push&status=success&per_page=1"
    )["workflow_runs"]
    if not runs:
        return None
    try:
        text = api(
            f"repos/{repository}/contents/config.yaml?ref={runs[0]['head_sha']}",
            accept="application/vnd.github.raw+json",
        )
        return build.parse_config(yaml.safe_load(text))
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
    except (build.ConfigError, yaml.YAMLError):
        pass
    return None


def config_changes(tools: list[build.Tool], previous: list[build.Tool] | None) -> dict[str, str]:
    """Return enabled tools whose build settings differ from the previous config."""
    def settings(tool: build.Tool) -> build.Tool:
        return dataclasses.replace(tool, note="", branch=None, track=True)

    built = {tool.name: settings(tool) for tool in previous or []}
    return {tool.name: tool.ref for tool in tools if tool.enabled and built.get(tool.name) != settings(tool)}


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
    parser.add_argument(
        "source", choices=("upstream", "config"),
        help="compare with upstream branches, or with the config of the last successful push",
    )
    args = parser.parse_args(argv)
    try:
        tools = build.load_config(args.config)
        if args.source == "upstream":
            changes = detect(tools)
        else:
            previous = last_pushed_config(os.environ["GITHUB_REPOSITORY"])
            if previous is None:
                build.log("::notice::No earlier successful push to compare with; building every tool")
            changes = config_changes(tools, previous)
        print(json.dumps(matrix(changes), separators=(",", ":")))
        return 0
    except (build.BuildError, OSError, ValueError, KeyError, TypeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
