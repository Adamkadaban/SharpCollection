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
from dataclasses import dataclass, replace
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
PATH_SEGMENT_RE = re.compile(r"[A-Za-z0-9 ._+()#-]+")
GLOB_SEGMENT_RE = re.compile(r"[A-Za-z0-9 ._+()#*?-]+")

TOOLCHAINS = ("msbuild", "dotnet", "csc")
REQUIRED_FIELDS = ("name", "repository", "ref", "solution", "artifacts")
OPTIONAL_FIELDS = (
    "configuration", "platform", "restore", "toolchain", "targets", "enabled", "note",
    "output", "aliases", "properties", "references", "branch", "track",
)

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
    "v4.5": (
        "microsoft.netframework.referenceassemblies.net45",
        "23a9f94ea3e2cb88cd8341af75b811c6fb5cb82516fc696e95ed4620279128e3",
    ),
    "v4.5.1": (
        "microsoft.netframework.referenceassemblies.net451",
        "770b33dfa64dc430c9d9ba4e1438b920dee905f7ea60791147d70689f68692d3",
    ),
    "v4.5.2": (
        "microsoft.netframework.referenceassemblies.net452",
        "4533ee146f03ee09f020d12812d02a9959b8a135bc2b867ceefd68e030de2cc2",
    ),
    "v4.6.1": (
        "microsoft.netframework.referenceassemblies.net461",
        "bd52289e5fb8765090bb189b399a06477a350c0863018a455b5e5d9e45298cc9",
    ),
    "v4.7": (
        "microsoft.netframework.referenceassemblies.net47",
        "b1e7f2ea457ee84fdacaa67d0b37445b31606e4f75c8939a57bf4a6836001d45",
    ),
    "v4.7.2": (
        "microsoft.netframework.referenceassemblies.net472",
        "ffa0a5570a39f911399164d0581ffddef99b5e3dfbaa5f220e5ce22969bcf57c",
    ),
    "v4.8": (
        "microsoft.netframework.referenceassemblies.net48",
        "8a7e348538e7eb91351696911689f49e3d4f63f8bab517432bbe159b8b1104a2",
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
class Target:
    framework: str
    platform: str = "Any CPU"
    artifacts: tuple[str, ...] | None = None
    output: str | None = None
    repository: str | None = None
    ref: str | None = None
    solution: str | None = None
    output_folder: str | None = None

    @property
    def folder(self) -> str:
        if self.output_folder:
            return self.output_folder
        version = self.framework.removeprefix("v").split(".")
        major, minor = int(version[0]), int(version[1])
        group = f"{major}.{minor}"
        if major == 4 and minor >= 6:
            group = "4.7"
        platform = "Any" if self.platform.lower() == "any cpu" else self.platform
        return f"NetFramework_{group}_{platform}"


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
    targets: tuple[Target, ...] = ()
    enabled: bool = True
    note: str = ""
    output: str | None = None
    aliases: tuple[str, ...] = ()
    properties: tuple[tuple[str, str], ...] = ()
    references: tuple[str, ...] = ()
    branch: str | None = None
    track: bool = True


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
    if not path.lower().endswith((".sln", ".slnx", ".csproj", ".cs")):
        raise ConfigError(f"must name a .sln, .csproj or .cs file, got {value!r}")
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


def _framework(value: Any) -> str:
    return _match(re.compile(r"v[0-9]+(?:\.[0-9]+){1,2}"), value, "a framework such as v4.7.2")


def _platform(value: Any) -> str:
    if value not in ("Any CPU", "x64", "x86"):
        raise ConfigError(f"must be 'Any CPU', 'x64' or 'x86', got {value!r}")
    return value


def _output(value: Any) -> str:
    path = _relative_path(value)
    if "/" in path or not path.lower().endswith((".exe", ".dll")):
        raise ConfigError(f"must name an .exe or .dll basename, got {value!r}")
    return path


def _targets(value: Any) -> tuple[Target, ...]:
    if not isinstance(value, list) or not value:
        raise ConfigError("targets must be a non-empty list")
    targets = []
    for index, entry in enumerate(value):
        if not isinstance(entry, dict):
            raise ConfigError(f"targets[{index}] must be a mapping")
        allowed = {"framework", "platform", "artifacts", "output", "repository", "ref", "solution", "folder"}
        if extra := entry.keys() - allowed:
            raise ConfigError(f"targets[{index}]: unknown field {sorted(extra)!r}")
        if "framework" not in entry:
            raise ConfigError(f"targets[{index}]: missing framework")
        target = Target(
            _framework(entry["framework"]),
            _platform(entry.get("platform", "Any CPU")),
            _artifacts(entry["artifacts"]) if "artifacts" in entry else None,
            _output(entry["output"]) if "output" in entry else None,
            _repository(entry["repository"]) if "repository" in entry else None,
            _match(REF_RE, entry["ref"], "a full 40-character commit SHA").lower() if "ref" in entry else None,
            _solution(entry["solution"]) if "solution" in entry else None,
            _folder(entry["folder"]) if "folder" in entry else None,
        )
        if target.folder in {item.folder for item in targets}:
            raise ConfigError(f"targets[{index}]: duplicate output folder {target.folder}")
        if (target.repository or target.ref or target.solution) and not (target.repository and target.ref):
            raise ConfigError(f"targets[{index}]: repository and ref must be set together")
        targets.append(target)
    return tuple(targets)


def _aliases(value: Any) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise ConfigError("aliases must be a list")
    aliases = tuple(_output(item) for item in value)
    if len({item.lower() for item in aliases}) != len(aliases):
        raise ConfigError("aliases must not repeat a name")
    return aliases


def _properties(value: Any) -> tuple[tuple[str, str], ...]:
    if not isinstance(value, dict):
        raise ConfigError("properties must be a mapping")
    result = []
    for key, item in value.items():
        name = _match(re.compile(r"[A-Za-z][A-Za-z0-9_]*"), key, "an MSBuild property name")
        if name in {"OutDir", "OutputPath", "TargetFrameworkRootPath", "Platform", "Configuration"}:
            raise ConfigError(f"property {name!r} is managed by the builder")
        result.append((name, _property(item)))
    return tuple(sorted(result))


def _references(value: Any) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise ConfigError("references must be a list")
    return tuple(_match(re.compile(r"[A-Za-z][A-Za-z0-9_.]*"), item, "an assembly name") for item in value)


def _folder(value: Any) -> str:
    return _match(re.compile(r"NetFramework_(4\.0|4\.5|4\.7)_(Any|x64|x86)"), value, "a published output folder")


def _note(value: Any) -> str:
    if not isinstance(value, str):
        raise ConfigError("note must be a string")
    return value


def _branch(value: Any) -> str:
    if not isinstance(value, str) or not value or value.startswith("-") or ".." in value or "//" in value:
        raise ConfigError("branch must be a safe Git branch name")
    value = value.removeprefix("refs/heads/")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]*", value) or value.endswith("."):
        raise ConfigError("branch must be a safe Git branch name")
    return value


VALIDATORS = {
    "name": lambda value: _match(NAME_RE, value, "a name matching [A-Za-z0-9][A-Za-z0-9_-]*"),
    "repository": _repository,
    "ref": lambda value: _match(REF_RE, value, "a full 40-character commit SHA").lower(),
    "solution": _solution,
    "artifacts": _artifacts,
    "configuration": _property,
    "platform": _platform,
    "restore": _restore,
    "toolchain": _toolchain,
    "targets": _targets,
    "enabled": _restore,
    "note": _note,
    "output": _output,
    "aliases": _aliases,
    "properties": _properties,
    "references": _references,
    "branch": _branch,
    "track": _restore,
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
    if entry.get("toolchain") == "csc" and not str(entry.get("solution", "")).lower().endswith(".cs"):
        errors.append(f"{label}.solution: csc requires a .cs source file")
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
    return json.dumps(
        {"include": [{"name": tool.name, "ref": tool.ref} for tool in tools if tool.enabled]},
        separators=(",", ":"),
    )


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
    if program is None and name == "csc" and os.name == "nt":
        windows = Path(os.environ.get("WINDIR", r"C:\Windows"))
        for framework in ("Framework64", "Framework"):
            candidate = windows / "Microsoft.NET" / framework / "v4.0.30319" / "csc.exe"
            if candidate.is_file():
                return str(candidate)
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


def dependency_frameworks(solution: Path, checkout: Path) -> set[str]:
    """Find classic framework packs required by referenced projects."""
    seen = set()
    frameworks = set()

    def visit(project: Path):
        if project in seen or not _inside(project, checkout) or not project.is_file():
            return
        seen.add(project)
        root = ElementTree.fromstring(project.read_bytes())
        for element in root.iter():
            tag = element.tag.rpartition("}")[2]
            if project != solution and tag in {"TargetFrameworkVersion", "TargetFramework", "TargetFrameworks"} and element.text:
                for value in re.split(r"[;,\s]+", element.text.strip()):
                    if value.startswith("v") and re.fullmatch(r"v[0-9]+(?:\.[0-9]+){1,2}", value):
                        frameworks.add(value)
                    elif value.startswith("net") and re.fullmatch(r"net[0-9]{2,3}", value):
                        digits = value[3:]
                        frameworks.add("v" + ".".join(digits))
            if tag == "ProjectReference" and element.attrib.get("Include"):
                visit(project.parent / element.attrib["Include"].replace("\\", "/"))

    if solution.suffix.lower() == ".csproj":
        visit(solution)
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


def reference_properties(
    solution: Path, checkout: Path, root: Path, frameworks: set[str] | None = None
) -> list[str]:
    """Return MSBuild properties selecting packaged reference assemblies, if any are needed."""
    explicit = frameworks is not None
    if frameworks is None:
        frameworks = target_frameworks(solution, checkout)
    available = set(REFERENCE_PACKAGES) if explicit else {"v3.5", "v4.0"}
    packaged = sorted(frameworks & available)
    if not packaged:
        if explicit and frameworks:
            raise BuildError(f"no pinned reference assembly package for {', '.join(sorted(frameworks))}")
        return []
    # The root path is global, so it would hide installed packs from the other projects.
    if unsupported := sorted(frameworks - available):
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


def csc_command(
    tool: Tool, target: Target, solution: Path, program: str, outdir: Path, references: Path
) -> list[str]:
    framework = target.framework
    if framework not in REFERENCE_PACKAGES:
        raise BuildError(f"no pinned compiler reference assembly for {framework}")
    directory = references / REFERENCE_PACKAGE_ROOT / ".NETFramework" / framework
    libs = sorted(directory.glob("*.dll"))
    imports = set(re.findall(r"^\s*using\s+([A-Za-z0-9_.]+)\s*;", solution.read_text(encoding="utf-8-sig", errors="replace"), re.MULTILINE))
    selected = [
        path for path in libs
        if path.name.lower() in {"mscorlib.dll", "microsoft.csharp.dll", "netstandard.dll"}
        or path.name.lower() in {"system.dll", "system.core.dll"}
        or any(namespace == path.stem or namespace.startswith(path.stem + ".") for namespace in imports)
    ]
    if not any(path.name.lower() == "mscorlib.dll" for path in selected):
        raise BuildError(f"{framework}: compiler reference assemblies are missing mscorlib.dll")
    platform = "anycpu" if target.platform == "Any CPU" else target.platform
    output = target.output or tool.output or f"{solution.stem}.exe"
    return [
        program, "/noconfig", "/nologo", "/target:exe", "/utf8output", "/warn:0", "/nostdlib+",
        f"/platform:{platform}", f"/out:{outdir / output}",
        *(f"/reference:{path}" for path in selected), str(solution),
    ]


def build_command(
    tool: Tool, solution: Path, program: str, properties: Sequence[str] = (),
    target: Target | None = None, framework_property: bool = True,
) -> list[str]:
    platform = target.platform if target else tool.platform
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
            if solution.suffix.lower() == ".csproj":
                directory = solution.parent
                for parent in solution.parents:
                    if any(parent.glob("*.sln")):
                        directory = parent
                        break
                    if (parent / ".git").exists():
                        break
                command.append(f"/p:SolutionDir={directory}{os.sep}")
    explicit = [f"/p:{key}={value}" for key, value in tool.properties]
    if target and tool.toolchain == "msbuild" and not any(key == "AllowUnsafeBlocks" for key, _ in tool.properties):
        explicit.append("/p:AllowUnsafeBlocks=true")
    if target:
        if framework_property:
            explicit.append(f"/p:TargetFrameworkVersion={target.framework}")
        explicit.append(f"/p:PlatformTarget={'AnyCPU' if platform == 'Any CPU' else platform}")
    return [
        *command,
        "/t:Build",
        f"/p:Configuration={tool.configuration}",
        f"/p:Platform={platform}",
        *explicit,
        *properties,
        "/m",
        # Lingering worker nodes would lock the temporary checkout on Windows.
        "/nodeReuse:false",
    ]


def collect_artifacts(tool: Tool, checkout: Path, preferred: Path | None = None,
                      patterns: tuple[str, ...] | None = None, strict: bool = False) -> list[Path]:
    """Return the files matched by the artifact globs, sorted by checkout-relative path."""
    found = set()
    for pattern in patterns or tool.artifacts:
        matches = []
        roots = (preferred,) if strict and preferred is not None else ((preferred, checkout) if preferred else (checkout,))
        for root in roots:
            matches = [
                path
                for path in root.glob(pattern)
                if path.is_file() and ".git" not in path.relative_to(checkout).parts
            ]
            if matches:
                break
        if not matches:
            if preferred is not None and strict and tool.output:
                extension = Path(tool.output).suffix
                candidates = [
                    path for path in preferred.rglob(f"*{extension}")
                    if path.is_file() and path.name.lower() == tool.output.lower()
                ]
                if candidates:
                    return candidates
                candidates = [path for path in preferred.rglob(f"*{extension}") if path.is_file()]
                if len(candidates) == 1:
                    return candidates
            raise BuildError(f"{tool.name}: artifact glob {pattern!r} matched no files")
        found.update(matches)

    sources = sorted(found, key=lambda path: path.relative_to(checkout).as_posix())
    if len(sources) > 1 and tool.output:
        merged = [source for source in sources if "ilmerge" in {part.lower() for part in source.parts}]
        if len(merged) == 1 and merged[0].name.lower() == tool.output.lower():
            return merged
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


def set_project_framework(solution: Path, framework: str, platform: str = "Any CPU",
                          configuration: str = "Release") -> bool:
    """Set a classic project target without propagating it into SDK-style dependencies."""
    if solution.suffix.lower() != ".csproj":
        return False
    text = solution.read_text(encoding="utf-8-sig", errors="replace")
    classic = re.compile(r"(<TargetFrameworkVersion>\s*)[^<]+(\s*</TargetFrameworkVersion>)")
    version = framework.removeprefix("v").replace(".", "")
    framework_set = False
    if classic.search(text):
        updated = classic.sub(lambda match: f"{match.group(1)}{framework}{match.group(2)}", text)
        framework_set = True
    else:
        sdk = re.compile(r"(<TargetFramework>\s*)[^<]+(\s*</TargetFramework>)")
        multi = re.compile(r"(<TargetFrameworks>\s*)[^<]+(\s*</TargetFrameworks>)")
        if sdk.search(text):
            updated = sdk.sub(lambda match: f"{match.group(1)}net{version}{match.group(2)}", text)
            framework_set = True
        elif multi.search(text):
            updated = multi.sub(lambda match: f"{match.group(1)}net{version}{match.group(2)}", text)
            framework_set = True
        else:
            updated = text
    if platform.lower() != "any cpu":
        groups = re.compile(
            r'(<PropertyGroup\b[^>]*\bCondition\s*=\s*)(["\'])(.*?)(\2)([^>]*>)(.*?)(</PropertyGroup>)',
            re.IGNORECASE | re.DOTALL,
        )
        has_platform = any(
            re.search(rf"{re.escape(configuration)}\s*\|\s*{re.escape(platform)}", match.group(3), re.IGNORECASE)
            for match in groups.finditer(updated)
        )
        if not has_platform:
            def clone(match):
                condition = match.group(3)
                if not re.search(rf"{re.escape(configuration)}\s*\|\s*Any\s*CPU", condition, re.IGNORECASE):
                    return match.group(0)
                condition = re.sub(r"Any\s*CPU", platform, condition, flags=re.IGNORECASE)
                body = match.group(6)
                if not re.search(r"<PlatformTarget>", body, re.IGNORECASE):
                    body += f"<PlatformTarget>{platform}</PlatformTarget>"
                return (match.group(0) + match.group(1) + match.group(2) + condition
                        + match.group(4) + match.group(5) + body + match.group(7))
            updated = groups.sub(clone, updated)
    if updated != text:
        solution.write_text(updated, encoding="utf-8-sig")
    return framework_set


def ensure_packages_config(solution: Path) -> None:
    """Restore legacy HintPath-only projects without modifying the upstream repository."""
    if solution.suffix.lower() != ".csproj":
        return
    manifest = solution.parent / "packages.config"
    if manifest.exists():
        return
    text = solution.read_text(encoding="utf-8-sig", errors="replace")
    packages = {}
    paths = re.findall(r"<HintPath>\s*([^<]+?)\s*</HintPath>", text)
    paths += re.findall(r'<Import\b[^>]*Project\s*=\s*["\']([^"\']+)["\']', text)
    for hint in paths:
        match = re.search(
            r"(?:^|[\\/])packages[\\/]([^\\/]+?)\.([0-9]+(?:\.[0-9]+){1,3}(?:[-+][A-Za-z0-9.-]+)?)(?=[\\/])",
            hint, re.IGNORECASE,
        )
        if match:
            name, version = match.groups()
            current = packages.get(name)
            if current is None or tuple(map(int, re.findall(r"\d+", version))) > tuple(map(int, re.findall(r"\d+", current))):
                packages[name] = version
    if not packages:
        return
    target = re.search(r"<TargetFrameworkVersion>\s*v?([0-9.]+)\s*</TargetFrameworkVersion>", text)
    framework = "net" + target.group(1).replace(".", "") if target else "net40"
    lines = [f'  <package id="{name}" version="{version}" targetFramework="{framework}" />'
             for name, version in sorted(packages.items())]
    manifest.write_text("<packages>\n" + "\n".join(lines) + "\n</packages>\n", encoding="utf-8")


def ensure_references(solution: Path, names: tuple[str, ...], references: Path, framework: str) -> None:
    if not names or solution.suffix.lower() != ".csproj":
        return
    text = solution.read_text(encoding="utf-8-sig", errors="replace")
    root = ElementTree.fromstring(text)
    existing = {
        element.attrib.get("Include", "").split(",")[0]
        for element in root.iter() if element.tag.rpartition("}")[2] == "Reference"
    }
    package_refs = {
        element.attrib.get("Include", "").split(",")[0]
        for element in root.iter() if element.tag.rpartition("}")[2] == "PackageReference"
    }
    missing = [name for name in names if name not in existing and name not in package_refs]
    directory = references / REFERENCE_PACKAGE_ROOT / ".NETFramework" / framework
    for name in names:
        if name not in existing:
            continue
        direct = directory / f"{name}.dll"
        facade = directory / "Facades" / f"{name}.dll"
        hint = direct if direct.is_file() else facade if facade.is_file() else None
        if hint is None:
            continue
        pattern = re.compile(
            rf'(<Reference\b[^>]*Include\s*=\s*["\']{re.escape(name)}(?:,[^"\']*)?["\'][^>]*>)(.*?)(</Reference>)',
            re.IGNORECASE | re.DOTALL,
        )
        def replace_hint(match, hint=hint):
            body = match.group(2)
            if re.search(r"<HintPath>", body, re.IGNORECASE):
                body = re.sub(r"(<HintPath>).*?(</HintPath>)",
                              lambda item, hint=hint: item.group(1) + str(hint) + item.group(2),
                              body, flags=re.IGNORECASE)
            else:
                body += f"<HintPath>{hint}</HintPath>"
            return match.group(1) + body + match.group(3)
        text = pattern.sub(replace_hint, text)
    if not missing and text == solution.read_text(encoding="utf-8-sig", errors="replace"):
        return
    items = []
    for name in missing:
        direct = directory / f"{name}.dll"
        facade = directory / "Facades" / f"{name}.dll"
        hint = direct if direct.is_file() else facade if facade.is_file() else None
        body = f"<HintPath>{hint}</HintPath>" if hint else ""
        items.append(f'<Reference Include="{name}">{body}</Reference>')
    group = "<ItemGroup>" + "".join(items) + "</ItemGroup>"
    if items:
        text = re.sub(r"</Project>\s*$", lambda _: group + "</Project>", text, flags=re.IGNORECASE)
    solution.write_text(text, encoding="utf-8-sig")


def sha256_file(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_output(tool: Tool, checkout: Path, sources: list[Path], destination: Path,
                 target: Target | None = None) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    records = []
    output_name = target.output if target and target.output else tool.output
    for source in sources:
        name = output_name if output_name and len(sources) == 1 else source.name
        if output_name and len(sources) != 1 and source.name.lower() != output_name.lower():
            raise BuildError(f"{tool.name}: output rename requires exactly one matching artifact")
        names = [name, *tool.aliases] if len(sources) == 1 else [name]
        for alias in names:
            if alias.lower() in {record["name"].lower() for record in records}:
                raise BuildError(f"{tool.name}: duplicate output name {alias!r}")
            output = destination / alias
            shutil.copyfile(source, output)
            records.append(
                {
                    "name": alias,
                    "source": source.relative_to(checkout).as_posix(),
                    "size": output.stat().st_size,
                    "sha256": sha256_file(output),
                }
            )
    manifest = {
        "tool": tool.name,
        "repository": tool.repository,
        "ref": tool.ref,
        "artifacts": records,
    }
    if target:
        manifest["target"] = {"framework": target.framework, "platform": target.platform, "folder": target.folder}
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
    if not tool.enabled:
        raise BuildError(f"{tool.name}: disabled: {tool.note or 'no reason provided'}")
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
        references = checkout.parent / "references"
        if not tool.targets:
            properties = reference_properties(solution, checkout, references) if tool.toolchain != "csc" else []
            if tool.toolchain == "csc":
                target = Target("v4.0", tool.platform)
                reference_properties(solution, checkout, references, {target.framework})
                output_root = checkout / ".sharpcollection-output"
                output_root.mkdir()
                run(csc_command(tool, target, solution, program, output_root, references), cwd=checkout, env=child_env())
                write_output(tool, checkout, collect_artifacts(tool, checkout, output_root, strict=True), destination)
            else:
                run(build_command(tool, solution, program, properties), cwd=checkout, env=child_env())
                write_output(tool, checkout, collect_artifacts(tool, checkout), destination)
            return destination
        frameworks = {target.framework for target in tool.targets}
        frameworks.update(dependency_frameworks(solution, checkout))
        properties = reference_properties(solution, checkout, references, frameworks)
        records = []
        checkouts = {(tool.repository, tool.ref): checkout}
        for target in tool.targets:
            source_tool = replace(
                tool, repository=target.repository or tool.repository,
                ref=target.ref or tool.ref, solution=target.solution or tool.solution,
            )
            source_key = (source_tool.repository, source_tool.ref)
            if source_key not in checkouts:
                target_checkout = Path(temporary).resolve() / f"source-{source_tool.ref}"
                checkout_source(source_tool, target_checkout, git)
                checkouts[source_key] = target_checkout
            target_checkout = checkouts[source_key]
            target_solution = target_checkout / source_tool.solution
            if not target_solution.is_file() or not _inside(target_solution, target_checkout):
                raise BuildError(f"{tool.name}: solution {source_tool.solution!r} not found in the checkout")
            output_root = target_checkout / ".sharpcollection-output" / target.folder
            output_root.mkdir(parents=True, exist_ok=True)
            if tool.toolchain == "csc":
                command = csc_command(source_tool, target, target_solution, program, output_root, references)
            else:
                framework_set = set_project_framework(
                    target_solution, target.framework, target.platform, tool.configuration
                )
                if source_tool.restore:
                    ensure_packages_config(target_solution)
                ensure_references(target_solution, source_tool.references, references, target.framework)
                command = build_command(source_tool, target_solution, program, [
                    *properties, f"/p:OutputPath={output_root}{os.sep}",
                    f"/p:OutDir={output_root}{os.sep}",
                ], target, framework_property=not framework_set)
            run(command, cwd=target_checkout, env=child_env())
            sources = collect_artifacts(source_tool, target_checkout, output_root, target.artifacts, strict=True)
            variant = destination / target.folder
            write_output(source_tool, target_checkout, sources, variant, target)
            manifest = json.loads((variant / MANIFEST_NAME).read_text(encoding="utf-8"))
            records.extend({
                **record, "folder": target.folder,
                "framework": target.framework, "platform": target.platform,
                "repository": source_tool.repository, "ref": source_tool.ref,
            } for record in manifest["artifacts"])
            (variant / MANIFEST_NAME).unlink()
            (variant / CHECKSUMS_NAME).unlink()
        destination.mkdir(parents=True, exist_ok=True)
        manifest = {"tool": tool.name, "repository": tool.repository, "ref": tool.ref, "artifacts": records}
        (destination / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        (destination / CHECKSUMS_NAME).write_text(
            "".join(f"{r['sha256']}  {r['folder']}/{r['name']}\n" for r in records),
            encoding="utf-8",
        )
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
    build.add_argument("--ref", help="override the configured upstream commit")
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
            if args.ref:
                ref = _match(REF_RE, args.ref, "a full 40-character commit SHA").lower()
                tool = replace(tool, ref=ref)
            log(f"{tool.name}: artifacts written to {build_tool(tool, args.output)}")
    except (BuildError, OSError) as error:
        log(f"error: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
