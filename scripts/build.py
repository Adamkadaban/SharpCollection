"""Validate config.yaml, emit the CI matrix, and build tools from pinned sources."""

from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import yaml

DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "config.yaml"
MANIFEST_NAME = "manifest.json"
CHECKSUMS_NAME = "SHA256SUMS"

NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
REPOSITORY_RE = re.compile(
    r"https://github\.com/[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?/(?P<repo>[A-Za-z0-9._-]+)"
)
REF_RE = re.compile(r"[0-9a-fA-F]{40}")
# Excludes ';', '%', '$' and '=', which MSBuild interprets in property values.
PROPERTY_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._-]*")
PATH_SEGMENT_RE = re.compile(r"[A-Za-z0-9 ._+()-]+")
GLOB_SEGMENT_RE = re.compile(r"[A-Za-z0-9 ._+()*?-]+")

TOOLCHAINS = ("msbuild", "dotnet")
REQUIRED_FIELDS = ("name", "repository", "ref", "solution", "artifacts")
OPTIONAL_FIELDS = ("configuration", "platform", "restore", "toolchain")

# Targeting packs that current Visual Studio releases no longer ship, keyed by
# TargetFrameworkVersion: NuGet package ID and SHA-256 of its .nupkg.
REFERENCE_PACKAGE_VERSION = "1.0.3"
REFERENCE_PACKAGES = {
    "v3.5": (
        "microsoft.netframework.referenceassemblies.net35",
        "b16156111a88670d91a757fbd465fcb4856e034b1a4d523ae2c41a470f3578f9",
    ),
    "v4.0": (
        "microsoft.netframework.referenceassemblies.net40",
        "54d6e20a1b61caf79395d6d71d091265e81f5a5705ac4ae52af45ca143c3c694",
    ),
}
REFERENCE_PACKAGE_URL = "https://api.nuget.org/v3-flatcontainer/{id}/{version}/{id}.{version}.nupkg"
REFERENCE_PACKAGE_ROOT = "build/"
DOWNLOAD_TIMEOUT_SECONDS = 120

SOLUTION_PROJECT_RE = re.compile(
    r'^\s*Project\("[^"]*"\)\s*=\s*"[^"]*",\s*"([^"]+\.csproj)"', re.IGNORECASE | re.MULTILINE
)

# Upstream builds run third-party code: withhold CI credentials and workflow command files.
STRIPPED_ENV_PREFIXES = ("GIT_", "GITHUB_", "GH_", "ACTIONS_", "INPUT_")


class BuildError(Exception):
    """An expected failure, reported to the user without a traceback."""


class ConfigError(BuildError):
    """The configuration is invalid."""


@dataclass(frozen=True)
class Tool:
    name: str
    repository: str
    ref: str
    solution: str
    artifacts: tuple[str, ...]
    configuration: str = "Release"
    platform: str = "Any CPU"
    restore: bool = True
    toolchain: str = "msbuild"


class _UniqueKeyLoader(yaml.SafeLoader):
    """SafeLoader that rejects duplicate keys instead of keeping the last one."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict:
        seen = set()
        for key, _ in node.value:
            if isinstance(key, yaml.ScalarNode):
                if key.value in seen:
                    raise yaml.constructor.ConstructorError(
                        None, None, f"duplicate key {key.value!r}", key.start_mark
                    )
                seen.add(key.value)
        return super().construct_mapping(node, deep)


def log(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def _match(pattern: re.Pattern[str], value: Any, expected: str) -> str:
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise ConfigError(f"must be {expected}, got {value!r}")
    return value


def _repository(value: Any) -> str:
    expected = "a URL of the form https://github.com/OWNER/REPO"
    _match(REPOSITORY_RE, value, expected)
    if REPOSITORY_RE.fullmatch(value)["repo"] in (".", "..", ".git"):
        raise ConfigError(f"must be {expected}, got {value!r}")
    return value


def _relative_path(value: Any, *, glob: bool = False) -> str:
    """Return a checkout-relative path with '/' separators, or raise ConfigError."""
    kind = "glob" if glob else "path"
    if not isinstance(value, str) or not value:
        raise ConfigError(f"must be a non-empty relative {kind}, got {value!r}")
    segment_re = GLOB_SEGMENT_RE if glob else PATH_SEGMENT_RE
    normalized = value.replace("\\", "/")
    for segment in normalized.split("/"):
        # Windows ignores trailing dots and spaces, so '.. ' would mean '..'.
        if (
            not segment_re.fullmatch(segment)
            or segment != segment.strip(" ")
            or segment.endswith(".")
            or segment.lower() == ".git"
            or ("**" in segment and segment != "**")
        ):
            raise ConfigError(f"must be a safe relative {kind} inside the checkout, got {value!r}")
    return normalized


def _solution(value: Any) -> str:
    path = _relative_path(value)
    if not path.lower().endswith((".sln", ".csproj")):
        raise ConfigError(f"must name a .sln or .csproj file, got {value!r}")
    return path


def _artifacts(value: Any) -> tuple[str, ...]:
    if not isinstance(value, list) or not value:
        raise ConfigError(f"must be a non-empty list of relative globs, got {value!r}")
    return tuple(_relative_path(item, glob=True) for item in value)


def _restore(value: Any) -> bool:
    if not isinstance(value, bool):
        raise ConfigError(f"must be true or false, got {value!r}")
    return value


def _toolchain(value: Any) -> str:
    if value not in TOOLCHAINS:
        raise ConfigError(f"must be one of {', '.join(TOOLCHAINS)}, got {value!r}")
    return value


def _property(value: Any) -> str:
    return _match(PROPERTY_RE, value, "letters, digits, spaces, '.', '_' or '-'")


VALIDATORS = {
    "name": lambda value: _match(NAME_RE, value, "a name matching [A-Za-z0-9][A-Za-z0-9_-]*"),
    "repository": _repository,
    "ref": lambda value: _match(REF_RE, value, "a full 40-character commit SHA").lower(),
    "solution": _solution,
    "artifacts": _artifacts,
    "configuration": _property,
    "platform": _property,
    "restore": _restore,
    "toolchain": _toolchain,
}


def _parse_tool(entry: Any, label: str, errors: list[str]) -> Tool | None:
    if not isinstance(entry, dict):
        errors.append(f"{label}: must be a mapping")
        return None
    before = len(errors)
    for field in entry:
        if field not in VALIDATORS:
            errors.append(f"{label}: unknown field {field!r}")
    for field in REQUIRED_FIELDS:
        if field not in entry:
            errors.append(f"{label}: missing required field {field!r}")
    values = {}
    for field in REQUIRED_FIELDS + OPTIONAL_FIELDS:
        if field in entry:
            try:
                values[field] = VALIDATORS[field](entry[field])
            except ConfigError as error:
                errors.append(f"{label}.{field}: {error}")
    return Tool(**values) if len(errors) == before else None


def parse_config(data: Any) -> list[Tool]:
    """Validate a decoded configuration, reporting every problem at once."""
    if not isinstance(data, dict):
        raise ConfigError("top level must be a mapping")
    errors = [f"unknown top-level field {key!r}" for key in data if key not in ("version", "tools")]
    version = data.get("version")
    if type(version) is not int or version != 1:
        errors.append(f"version: must be 1, got {version!r}")
    entries = data.get("tools")
    if not isinstance(entries, list) or not entries:
        errors.append("tools: must be a non-empty list")
        entries = []

    tools = []
    names: dict[str, str] = {}
    for index, entry in enumerate(entries):
        label = f"tools[{index}]"
        tool = _parse_tool(entry, label, errors)
        if tool is not None:
            tools.append(tool)
        name = entry.get("name") if isinstance(entry, dict) else None
        if isinstance(name, str):
            # Names become directories, which are case-insensitive on Windows.
            first = names.setdefault(name.lower(), label)
            if first != label:
                errors.append(f"{label}.name: {name!r} duplicates {first}")
    if errors:
        raise ConfigError("\n  ".join(["invalid configuration:", *errors]))
    return tools


def load_config(path: Path) -> list[Tool]:
    try:
        data = yaml.load(path.read_text(encoding="utf-8"), Loader=_UniqueKeyLoader)
    except (OSError, UnicodeDecodeError) as error:
        raise ConfigError(f"cannot read {path}: {error}") from error
    except (yaml.YAMLError, ValueError, RecursionError) as error:
        raise ConfigError(f"cannot parse {path}: {error}") from error
    return parse_config(data)


def matrix_json(tools: list[Tool]) -> str:
    return json.dumps({"include": [{"name": tool.name} for tool in tools]}, separators=(",", ":"))


def child_env() -> dict[str, str]:
    return {
        key: value
        for key, value in os.environ.items()
        if not key.upper().startswith(STRIPPED_ENV_PREFIXES)
    }


def git_env() -> dict[str, str]:
    return child_env() | {
        "GIT_ASKPASS": "",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0",
    }


def find_program(name: str) -> str:
    program = shutil.which(name)
    if program is None:
        raise BuildError(f"{name!r} was not found on PATH")
    return program


def run(command: list[str], *, cwd: Path, env: dict[str, str], capture: bool = False) -> str:
    log(f"+ {subprocess.list2cmdline(command)}")
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            env=env,
            check=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE if capture else None,
            text=True,
        )
    except subprocess.CalledProcessError as error:
        raise BuildError(
            f"command failed with exit code {error.returncode}: {command[0]}"
        ) from error
    except OSError as error:
        raise BuildError(f"cannot run {command[0]}: {error}") from error
    return result.stdout or ""


def checkout_source(tool: Tool, checkout: Path, git: str) -> None:
    """Fetch only the pinned commit, anonymously, and verify that it is checked out."""
    checkout.mkdir()
    env = git_env()
    base = [git]
    for setting in (
        "credential.helper=",
        "http.extraHeader=",
        "http.https://github.com/.extraHeader=",
        f"core.hooksPath={os.devnull}",
        "core.fsmonitor=false",
        "core.autocrlf=false",
        "core.longpaths=true",
        "protocol.allow=never",
        "protocol.https.allow=always",
    ):
        base += ["-c", setting]

    run([*base, "init", "--quiet", "--template="], cwd=checkout, env=env)
    run(
        [*base, "fetch", "--quiet", "--no-tags", "--depth=1", "--", tool.repository, tool.ref],
        cwd=checkout,
        env=env,
    )
    run([*base, "checkout", "--quiet", "--detach", tool.ref], cwd=checkout, env=env)
    head = run([*base, "rev-parse", "--verify", "HEAD"], cwd=checkout, env=env, capture=True)
    if head.strip() != tool.ref:
        raise BuildError(f"{tool.name}: HEAD is {head.strip()!r}, expected {tool.ref}")


def _inside(path: Path, root: Path) -> bool:
    return path.resolve().is_relative_to(root.resolve())


def target_frameworks(solution: Path, checkout: Path) -> set[str]:
    """Return every TargetFrameworkVersion declared by the solution's C# projects."""
    projects = [solution]
    if solution.suffix.lower() == ".sln":
        text = solution.read_text(encoding="utf-8-sig", errors="replace")
        projects = [
            solution.parent / name.replace("\\", "/") for name in SOLUTION_PROJECT_RE.findall(text)
        ]
    frameworks = set()
    for project in projects:
        if not _inside(project, checkout) or not project.is_file():
            raise BuildError(f"project {str(project)!r} not found in the checkout")
        try:
            root = ElementTree.fromstring(project.read_bytes())
        except ElementTree.ParseError as error:
            raise BuildError(f"cannot parse {project.name}: {error}") from error
        for element in root.iter():
            # Classic projects use the MSBuild XML namespace; SDK-style ones have none.
            if element.tag.rpartition("}")[2] == "TargetFrameworkVersion" and element.text:
                frameworks.add(element.text.strip())
    return frameworks


def install_reference_assemblies(framework: str, root: Path) -> None:
    """Download a pinned reference assembly package and extract its .NETFramework folder."""
    package, expected = REFERENCE_PACKAGES[framework]
    url = REFERENCE_PACKAGE_URL.format(id=package, version=REFERENCE_PACKAGE_VERSION)
    log(f"downloading {url}")
    root.mkdir(parents=True, exist_ok=True)
    archive = root / f"{package}.nupkg"
    try:
        with (
            urllib.request.urlopen(url, timeout=DOWNLOAD_TIMEOUT_SECONDS) as response,
            archive.open("wb") as stream,
        ):
            shutil.copyfileobj(response, stream)
    except (OSError, http.client.HTTPException) as error:
        raise BuildError(f"cannot download {url}: {error}") from error
    actual = sha256_file(archive)
    if actual != expected:
        raise BuildError(f"{url}: SHA-256 is {actual}, expected {expected}")

    with zipfile.ZipFile(archive) as package_zip:
        for member in package_zip.namelist():
            if member.startswith(f"{REFERENCE_PACKAGE_ROOT}.NETFramework/{framework}/"):
                package_zip.extract(member, root)
    archive.unlink()
    directory = root / REFERENCE_PACKAGE_ROOT / ".NETFramework" / framework
    for required in ("mscorlib.dll", "RedistList/FrameworkList.xml"):
        if not (directory / required).is_file():
            raise BuildError(f"{url}: missing {required} for {framework}")


def reference_properties(solution: Path, checkout: Path, root: Path) -> list[str]:
    """Return MSBuild properties selecting packaged reference assemblies, if any are needed."""
    frameworks = target_frameworks(solution, checkout)
    packaged = sorted(frameworks & REFERENCE_PACKAGES.keys())
    if not packaged:
        return []
    # The root path is global, so it would hide installed packs from the other projects.
    if unsupported := sorted(frameworks - REFERENCE_PACKAGES.keys()):
        raise BuildError(
            f"{solution.name} mixes {', '.join(packaged)} with {', '.join(unsupported)}, "
            "which has no pinned reference assembly package"
        )
    for framework in packaged:
        install_reference_assemblies(framework, root)
    # MSBuild concatenates this with ".NETFramework", so the trailing separator is required.
    properties = [f"/p:TargetFrameworkRootPath={root / REFERENCE_PACKAGE_ROOT}{os.sep}"]
    if "v3.5" in packaged:
        # MSBuild otherwise fails unless .NET Framework 3.5 SP1 is installed in the GAC.
        properties.append("/p:BypassFrameworkInstallChecks=true")
    return properties


def build_command(
    tool: Tool, solution: Path, program: str, properties: Sequence[str] = ()
) -> list[str]:
    platform = tool.platform
    # Solutions call it "Any CPU"; project conditions compare against "AnyCPU".
    if solution.suffix.lower() == ".csproj" and platform.lower() == "any cpu":
        platform = "AnyCPU"
    command = [program]
    if tool.toolchain == "dotnet":
        command.append("msbuild")
    command.append(str(solution))
    if tool.restore:
        command.append("/restore")
        if tool.toolchain == "msbuild":
            # Without this, /restore silently ignores packages.config projects.
            command.append("/p:RestorePackagesConfig=true")
    return [
        *command,
        "/t:Build",
        f"/p:Configuration={tool.configuration}",
        f"/p:Platform={platform}",
        *properties,
        "/m",
        # Lingering worker nodes would lock the temporary checkout on Windows.
        "/nodeReuse:false",
    ]


def collect_artifacts(tool: Tool, checkout: Path) -> list[Path]:
    """Return the files matched by the artifact globs, sorted by checkout-relative path."""
    found = set()
    for pattern in tool.artifacts:
        matches = [
            path
            for path in checkout.glob(pattern)
            if path.is_file() and ".git" not in path.relative_to(checkout).parts
        ]
        if not matches:
            raise BuildError(f"{tool.name}: artifact glob {pattern!r} matched no files")
        found.update(matches)

    sources = sorted(found, key=lambda path: path.relative_to(checkout).as_posix())
    by_name = {MANIFEST_NAME.lower(): "generated file", CHECKSUMS_NAME.lower(): "generated file"}
    for source in sources:
        relative = source.relative_to(checkout).as_posix()
        if not _inside(source, checkout):
            raise BuildError(f"{tool.name}: artifact {relative!r} resolves outside the checkout")
        other = by_name.setdefault(source.name.lower(), relative)
        if other != relative:
            raise BuildError(
                f"{tool.name}: artifact name collision for {source.name!r}: {other}, {relative}"
            )
    return sources


def sha256_file(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_output(tool: Tool, checkout: Path, sources: list[Path], destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    records = []
    for source in sources:
        target = destination / source.name
        shutil.copyfile(source, target)
        records.append(
            {
                "name": source.name,
                "source": source.relative_to(checkout).as_posix(),
                "size": target.stat().st_size,
                "sha256": sha256_file(target),
            }
        )
    manifest = {
        "tool": tool.name,
        "repository": tool.repository,
        "ref": tool.ref,
        "artifacts": records,
    }
    # Fixed newlines keep the output identical across platforms and usable by sha256sum -c.
    (destination / MANIFEST_NAME).write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    (destination / CHECKSUMS_NAME).write_text(
        "".join(f"{record['sha256']}  {record['name']}\n" for record in records),
        encoding="utf-8",
        newline="\n",
    )


def build_tool(tool: Tool, output: Path) -> Path:
    """Build one tool and return the directory holding its artifacts."""
    destination = output.resolve() / tool.name
    if destination.exists() and (not destination.is_dir() or any(destination.iterdir())):
        raise BuildError(f"output {destination} already exists and is not an empty directory")
    git = find_program("git")
    program = find_program(tool.toolchain)

    with tempfile.TemporaryDirectory(
        prefix="sharpcollection-", ignore_cleanup_errors=True
    ) as temporary:
        checkout = Path(temporary).resolve() / "source"
        checkout_source(tool, checkout, git)
        solution = checkout / tool.solution
        if not solution.is_file() or not _inside(solution, checkout):
            raise BuildError(f"{tool.name}: solution {tool.solution!r} not found in the checkout")
        properties = reference_properties(solution, checkout, checkout.parent / "references")
        run(build_command(tool, solution, program, properties), cwd=checkout, env=child_env())
        write_output(tool, checkout, collect_artifacts(tool, checkout), destination)
    return destination


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("validate", help="validate the configuration")
    commands.add_parser("matrix", help="print the GitHub Actions matrix as JSON")
    build = commands.add_parser("build", help="build one configured tool")
    build.add_argument("tool")
    build.add_argument("--output", type=Path, required=True)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        tools = load_config(args.config)
        if args.command == "validate":
            log(f"{args.config}: {len(tools)} tool(s) valid")
        elif args.command == "matrix":
            print(matrix_json(tools))
        else:
            tool = next((tool for tool in tools if tool.name == args.tool), None)
            if tool is None:
                known = ", ".join(tool.name for tool in tools)
                raise BuildError(f"unknown tool {args.tool!r}; configured tools: {known}")
            log(f"{tool.name}: artifacts written to {build_tool(tool, args.output)}")
    except (BuildError, OSError) as error:
        log(f"error: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
