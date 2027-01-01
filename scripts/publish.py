"""Publish verified build outputs and refresh the generated catalog."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

import build
import changes

START = "<!-- catalog:start -->"
END = "<!-- catalog:end -->"
PLAN_ARTIFACT = "build-plan"
FOLDER_RE = re.compile(r"NetFramework_(4\.0|4\.5|4\.7)_(Any|x64|x86)")
NAME_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*\.(exe|dll)", re.IGNORECASE)


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def find_manifests(root: Path) -> dict[str, Path]:
    """Map each downloaded artifact to its manifest at <artifact>/<tool>/manifest.json.

    The artifact name comes from the workflow, but its contents come from a job that ran
    upstream code, so a tool is accepted only from the artifact that carries its name.
    """
    if not root.is_dir():
        raise build.BuildError(f"artifact directory does not exist: {root}")
    manifests = {}
    for directory in sorted(root.iterdir()):
        if directory.name == PLAN_ARTIFACT:
            continue
        manifest = directory / directory.name / build.MANIFEST_NAME
        if not manifest.is_file():
            raise build.BuildError(f"{directory}: expected {directory.name}/{build.MANIFEST_NAME}")
        manifests[directory.name] = manifest
    if not manifests:
        raise build.BuildError(f"no tool artifacts found in {root}")
    return manifests


def checked_name(value: object) -> str:
    if not isinstance(value, str) or not NAME_RE.fullmatch(value):
        raise build.BuildError(f"invalid binary name: {value!r}")
    return value


def checked_folder(value: object) -> str:
    if not isinstance(value, str) or not FOLDER_RE.fullmatch(value):
        raise build.BuildError(f"invalid output folder: {value!r}")
    return value


def read_artifacts(
    manifests: dict[str, Path], tools: list[build.Tool]
) -> dict[tuple[str, str], tuple[Path, str]]:
    configured = {tool.name: tool for tool in tools}
    outputs = {}
    for name, manifest in manifests.items():
        data = json.loads(manifest.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise build.BuildError(f"{manifest}: manifest must be an object")
        if data.get("tool") != name:
            raise build.BuildError(f"{manifest}: artifact {name!r} claims to be {data.get('tool')!r}")
        if name not in configured:
            raise build.BuildError(f"{manifest}: unknown tool {name!r}")
        tool = configured[name]
        if not tool.enabled:
            raise build.BuildError(f"{manifest}: disabled tool {name!r} cannot be published")
        if data.get("repository") != tool.repository or data.get("ref") != tool.ref:
            raise build.BuildError(f"{manifest}: source does not match the configured commit")
        checksums = manifest.with_name("SHA256SUMS")
        if not checksums.is_file():
            raise build.BuildError(f"{manifest}: missing SHA256SUMS")
        sums = {}
        for line in checksums.read_text(encoding="utf-8").splitlines():
            if len(line) < 67 or line[64:66] != "  ":
                raise build.BuildError(f"{checksums}: malformed checksum line")
            value, path = line[:64], line[66:]
            if not re.fullmatch(r"[0-9a-f]{64}", value):
                raise build.BuildError(f"{checksums}: malformed SHA-256")
            if path in sums:
                raise build.BuildError(f"{checksums}: duplicate checksum path {path!r}")
            sums[path] = value
        records = data.get("artifacts")
        if not isinstance(records, list) or not records:
            raise build.BuildError(f"{manifest}: no artifacts")
        for record in records:
            if not isinstance(record, dict):
                raise build.BuildError(f"{manifest}: artifact record must be an object")
            folder = checked_folder(record.get("folder"))
            binary = checked_name(record.get("name"))
            if tool.output and binary.lower() not in {name.lower() for name in (tool.output, *tool.aliases)}:
                raise build.BuildError(f"{manifest}: unexpected binary {binary!r}")
            if tool.targets and folder not in {target.folder for target in tool.targets}:
                raise build.BuildError(f"{manifest}: unexpected folder {folder!r}")
            if tool.targets:
                target = next(target for target in tool.targets if target.folder == folder)
                if (record.get("repository"), record.get("ref")) != (
                    target.repository or tool.repository, target.ref or tool.ref
                ):
                    raise build.BuildError(f"{manifest}: target source does not match {folder!r}")
            relative = f"{folder}/{binary}"
            source = manifest.parent / folder / binary
            if not source.is_file() or not source.resolve().is_relative_to(manifest.parent.resolve()):
                raise build.BuildError(f"{manifest}: missing or unsafe artifact {relative!r}")
            expected = record.get("sha256")
            if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
                raise build.BuildError(f"{manifest}: invalid artifact hash for {relative}")
            if sums.get(relative) != expected or digest(source) != expected:
                raise build.BuildError(f"{manifest}: checksum mismatch for {relative}")
            if record.get("size") != source.stat().st_size:
                raise build.BuildError(f"{manifest}: size mismatch for {relative}")
            key = (folder, binary.lower())
            if key in outputs:
                raise build.BuildError(f"multiple tools publish {folder}/{binary}")
            outputs[key] = (source, binary)
    return outputs


def catalog(tools: list[build.Tool]) -> str:
    rows = [
        "| Tool | .NET 4.0 | .NET 4.5 | .NET 4.7 |",
        "| --- | :---: | :---: | :---: |",
    ]
    notes = {}
    sources = []
    for tool in tools:
        variants = {target.folder for target in tool.targets}
        availability = []
        for version in ("4.0", "4.5", "4.7"):
            platforms = [
                platform for platform in ("Any", "x64", "x86")
                if f"NetFramework_{version}_{platform}" in variants
            ]
            if not platforms:
                availability.append("&#10007;")
            elif not tool.enabled:
                availability.append("Off")
            elif len(platforms) == 3:
                availability.append("&#10003;")
            else:
                availability.append(f"&#10003; ({', '.join(platforms)})")
        label = tool.name
        if tool.note:
            number = notes.setdefault(tool.note, len(notes) + 1)
            label += f" <sup>{number}</sup>"
        rows.append(f"| {label} | {' | '.join(availability)} |")
        names = [tool.output or f"{tool.name}.exe", *tool.aliases]
        binaries = ", ".join(f"`{name}`" for name in names)
        sources.append(f"- [{tool.repository.removeprefix('https://github.com/')}]({tool.repository}): {binaries}")
    if notes:
        rows.extend(["", "### Footnotes", ""])
        rows.extend(f"{number}. {' '.join(note.splitlines())}" for note, number in notes.items())
    rows.extend([
        "", "## Sources / Credits", "",
        "Upstream repositories and filenames from `config.yaml`, including historical names and aliases:",
        "", *sources,
    ])
    return "\n".join(rows)


def update_readme(repository: Path, tools: list[build.Tool]) -> bool:
    path = repository / "README.md"
    text = path.read_text(encoding="utf-8")
    updated = render_readme(text, tools)
    if updated == text:
        return False
    path.write_text(updated, encoding="utf-8")
    return True


def render_readme(text: str, tools: list[build.Tool]) -> str:
    if text.count(START) != 1 or text.count(END) != 1:
        raise build.BuildError("README.md must contain exactly one catalog start and end marker")
    before, remainder = text.split(START)
    _, after = remainder.split(END)
    return f"{before}{START}\n{catalog(tools)}\n{END}{after}"


def publish(root: Path, repository: Path, changes_file: Path | None = None) -> int:
    manifests = find_manifests(root)
    config = repository / "config.yaml"
    if changes_file is not None:
        detected = changes.read_changes(changes_file)
        if unexpected := sorted(manifests.keys() - detected.keys()):
            raise build.BuildError(f"artifacts for unchanged tools: {', '.join(unexpected)}")
        for name in sorted(detected.keys() - manifests.keys()):
            build.log(f"::warning::{name} did not build; keeping its published binaries and pinned commit")
        # Leaving the old commit in place makes the next scheduled run retry a failed tool.
        changes.apply_changes(config, {name: detected[name] for name in manifests})
    tools = build.load_config(config)
    outputs = read_artifacts(manifests, tools)
    changed = 0
    for (folder, _), (source, binary) in sorted(outputs.items()):
        destination = repository / folder / binary
        destination.parent.mkdir(parents=True, exist_ok=True)
        readme = destination.parent / "README.md"
        if not readme.exists():
            readme.touch()
        if destination.is_file() and digest(destination) == digest(source):
            continue
        with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as temporary:
            temporary_path = Path(temporary.name)
            shutil.copyfile(source, temporary_path)
        temporary_path.replace(destination)
        changed += 1
    update_readme(repository, tools)
    return changed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--readme-only", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--changes", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.readme_only:
            tools = build.load_config(args.repository / "config.yaml")
            if args.check:
                text = (args.repository / "README.md").read_text(encoding="utf-8")
                if render_readme(text, tools) != text:
                    raise build.BuildError("README catalog is stale; run publish.py --readme-only")
            else:
                update_readme(args.repository, tools)
        elif args.artifacts is None:
            raise build.BuildError("--artifacts is required unless --readme-only is used")
        else:
            changed = publish(args.artifacts, args.repository, args.changes)
            print(f"{changed} changed binary file(s)")
        return 0
    except (build.BuildError, OSError, ValueError, KeyError, TypeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
