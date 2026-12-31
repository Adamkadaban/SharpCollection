"""Check that every artifact in this run was uploaded by the build job of the same tool.

Artifact storage is shared by the whole run, so upstream code that took over one build machine
could replace another tool's artifact. Each build job therefore reports its artifact digest as an
annotation, which is stored on that job's own check run.
"""

from __future__ import annotations

import os
import re
import sys
from collections.abc import Callable, Iterable

import build
import changes
import publish

ANNOTATION_TITLE = "artifact-digest"
JOB_PREFIX = "Build "
DIGEST_RE = re.compile(r"[0-9a-f]{64}")
PAGE_SIZE = 100


def fetch_all(path: str, key: str | None = None) -> list[dict]:
    items = []
    page = 1
    while True:
        separator = "&" if "?" in path else "?"
        data = changes.api_json(f"{path}{separator}per_page={PAGE_SIZE}&page={page}")
        batch = data[key] if key else data
        items += batch
        if len(batch) < PAGE_SIZE:
            return items
        page += 1


def verify(artifacts: Iterable[dict], jobs: Iterable[dict], annotations: Callable[[int], list[dict]]) -> int:
    builds: dict[str, list[int]] = {}
    for job in jobs:
        if job["name"].startswith(JOB_PREFIX) and job["conclusion"] == "success":
            builds.setdefault(job["name"].removeprefix(JOB_PREFIX), []).append(job["id"])
    checked = 0
    for artifact in artifacts:
        name = artifact["name"]
        if name == publish.PLAN_ARTIFACT:
            continue
        recorded = {
            note["message"].strip()
            for job in builds.get(name, [])
            for note in annotations(job)
            if note["title"] == ANNOTATION_TITLE
        }
        digest = (artifact.get("digest") or "").removeprefix("sha256:")
        if not DIGEST_RE.fullmatch(digest) or digest not in recorded:
            raise build.BuildError(f"artifact {name!r} does not match the digest reported by its build job")
        checked += 1
    return checked


def main() -> int:
    try:
        repository = f"repos/{os.environ['GITHUB_REPOSITORY']}"
        run = f"{repository}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
        checked = verify(
            fetch_all(f"{run}/artifacts", "artifacts"),
            # Re-running failed jobs keeps artifacts from the earlier attempts.
            fetch_all(f"{run}/jobs?filter=all", "jobs"),
            lambda job: fetch_all(f"{repository}/check-runs/{job}/annotations"),
        )
        print(f"{checked} artifact(s) match their build jobs")
        return 0
    except (build.BuildError, OSError, ValueError, KeyError, TypeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
