import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import build

REF = "0123456789abcdef0123456789abcdef01234567"


def entry(**overrides):
    return {
        "name": "Example",
        "repository": "https://github.com/owner/Example",
        "ref": REF,
        "solution": "Example.sln",
        "artifacts": ["Example/bin/Release/*.exe"],
    } | overrides


def parse(*entries):
    return build.parse_config({"version": 1, "tools": list(entries)})


class TempDirTestCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def write(self, relative, content=b"data"):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path


class ValidationTests(unittest.TestCase):
    def assert_rejected(self, field, values):
        for value in values:
            with (
                self.subTest(field=field, value=value),
                self.assertRaisesRegex(build.ConfigError, rf"tools\[0\]\.{field}: "),
            ):
                parse(entry(**{field: value}))

    def test_applies_defaults_and_normalizes(self):
        (tool,) = parse(entry(ref=REF.upper(), solution="src\\Example.csproj"))
        self.assertEqual(
            (tool.configuration, tool.platform, tool.restore, tool.toolchain),
            ("Release", "Any CPU", True, "msbuild"),
        )
        self.assertEqual((tool.ref, tool.solution), (REF, "src/Example.csproj"))

    def test_rejects_unsafe_names(self):
        self.assert_rejected("name", ["", "-x", "_x", "a b", "a/b", "..", "a\n", 1])

    def test_rejects_mutable_or_malformed_refs(self):
        self.assert_rejected("ref", ["main", "v1.0", REF[:-1], REF + "0", REF + "\n", "g" * 40, 1])

    def test_rejects_non_github_https_urls(self):
        self.assert_rejected(
            "repository",
            [
                "http://github.com/owner/repo",
                "git@github.com:owner/repo",
                "https://github.com.evil.test/owner/repo",
                "https://token@github.com/owner/repo",
                "https://github.com/owner/repo?x=1",
                "https://github.com/owner/repo/tree/main",
                "https://github.com/owner/..",
                "https://github.com/--upload-pack/repo",
                "ext::sh -c id",
            ],
        )

    def test_rejects_unsafe_paths(self):
        unsafe = [
            "/abs/a.sln",
            "../a.sln",
            "a/../../a.sln",
            "a\\..\\..\\a.sln",
            ".. /a.sln",
            "C:\\a.sln",
            "C:a.sln",
            "\\\\server\\share\\a.sln",
            "a//a.sln",
            ".git/a.sln",
            "$(HOME)/a.sln",
            "",
            None,
        ]
        self.assert_rejected("solution", [*unsafe, "*.sln", "build.proj"])
        self.assert_rejected("artifacts", [[value] for value in unsafe])
        self.assert_rejected("artifacts", [[], "a.exe", ["../*.exe"], ["**/../*"], ["a**/b"]])

    def test_rejects_property_injection_and_wrong_types(self):
        self.assert_rejected("configuration", ["Release;PreBuildEvent=calc", "$(X)", "%3B", ""])
        self.assert_rejected("platform", ["x64;A=B", 64])
        self.assert_rejected("restore", ["false", 0, None])
        self.assert_rejected("toolchain", ["make", ["msbuild"]])

    def test_rejects_unknown_and_missing_fields_together(self):
        bad = entry(command="calc")
        del bad["ref"]
        with self.assertRaises(build.ConfigError) as caught:
            parse(bad)
        self.assertIn("unknown field 'command'", str(caught.exception))
        self.assertIn("missing required field 'ref'", str(caught.exception))

    def test_rejects_case_insensitive_duplicate_names(self):
        with self.assertRaisesRegex(
            build.ConfigError, r"tools\[1\]\.name: .*duplicates tools\[0\]"
        ):
            parse(entry(), entry(name="EXAMPLE"))

    def test_rejects_bad_top_level(self):
        for data in (
            None,
            [],
            {"version": 1},
            {"version": 1, "tools": []},
            {"version": 2, "tools": [entry()]},
            {"version": True, "tools": [entry()]},
            {"version": 1, "tools": ["x"]},
            {"version": 1, "tools": [entry()], "extra": 1},
        ):
            with self.subTest(data=data), self.assertRaises(build.ConfigError):
                build.parse_config(data)


class CommandLineTests(TempDirTestCase):
    def main(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = build.main(["--config", str(self.root / "config.yaml"), *args])
        return code, stdout.getvalue(), stderr.getvalue()

    def test_matrix_is_the_only_stdout(self):
        config = {"version": 1, "tools": [entry(), entry(name="Second")]}
        self.write("config.yaml", json.dumps(config).encode())
        self.assertEqual(
            self.main("matrix"),
            (0, f'{{"include":[{{"name":"Example","ref":"{REF}"}},{{"name":"Second","ref":"{REF}"}}]}}\n', ""),
        )

    def test_build_ref_override(self):
        self.write("config.yaml", json.dumps({"version": 1, "tools": [entry()]}).encode())
        with mock.patch.object(build, "build_tool", return_value=Path("output")) as mocked:
            code, _, _ = self.main("build", "Example", "--ref", "a" * 40, "--output", "output")
        self.assertEqual(code, 0)
        self.assertEqual(mocked.call_args.args[0].ref, "a" * 40)

    def test_bad_yaml_fails_without_stdout(self):
        for content, message in (
            (b"version: 1\nversion: 1\n", "duplicate key 'version'"),
            (b"!!python/object/apply:os.system [id]", "could not determine a constructor"),
            (b"a: [", "cannot parse"),
            (b"\xff", "cannot read"),
        ):
            with self.subTest(content=content):
                self.write("config.yaml", content)
                code, stdout, stderr = self.main("matrix")
                self.assertEqual((code, stdout), (1, ""))
                self.assertIn(message, stderr)

    def test_unknown_tool(self):
        self.write("config.yaml", json.dumps({"version": 1, "tools": [entry()]}).encode())
        code, _, stderr = self.main("build", "Missing", "--output", str(self.root / "out"))
        self.assertEqual(code, 1)
        self.assertIn("unknown tool 'Missing'; configured tools: Example", stderr)


class BuildCommandTests(unittest.TestCase):
    def test_msbuild_solution(self):
        (tool,) = parse(entry())
        self.assertEqual(
            build.build_command(tool, Path("Example.sln"), "msbuild"),
            [
                "msbuild",
                "Example.sln",
                "/restore",
                "/p:RestorePackagesConfig=true",
                "/t:Build",
                "/p:Configuration=Release",
                "/p:Platform=Any CPU",
                "/m",
                "/nodeReuse:false",
            ],
        )

    def test_dotnet_project_without_restore(self):
        (tool,) = parse(entry(toolchain="dotnet", restore=False, solution="Example.csproj"))
        command = build.build_command(tool, Path("Example.csproj"), "dotnet")
        self.assertEqual(command[:3], ["dotnet", "msbuild", "Example.csproj"])
        self.assertNotIn("/restore", command)
        self.assertNotIn("/p:RestorePackagesConfig=true", command)
        self.assertIn("/p:Platform=AnyCPU", command)


class ArtifactTests(TempDirTestCase):
    def collect(self, *patterns):
        (tool,) = parse(entry(artifacts=list(patterns)))
        return [
            path.relative_to(self.root).as_posix()
            for path in build.collect_artifacts(tool, self.root)
        ]

    def test_overlapping_globs_are_sorted_and_deduplicated(self):
        self.write("bin/b.exe")
        self.write("bin/a.dll")
        self.write(".git/c.exe")
        self.assertEqual(self.collect("bin/*", "**/*.exe"), ["bin/a.dll", "bin/b.exe"])

    def test_unmatched_glob(self):
        self.write("a.exe")
        with self.assertRaisesRegex(build.BuildError, r"'\*\.dll' matched no files"):
            self.collect("*.exe", "*.dll")

    def test_name_collisions(self):
        self.write("x/Tool.exe")
        self.write("y/tool.exe")
        self.write("z/Manifest.json")
        for pattern in ("*/*.exe", "z/*"):
            with self.subTest(pattern=pattern), self.assertRaisesRegex(build.BuildError, "collision"):
                self.collect(pattern)

    def test_symlink_escaping_checkout(self):
        with tempfile.TemporaryDirectory() as outside:
            secret = Path(outside, "secret")
            secret.write_text("secret")
            try:
                (self.root / "a.exe").symlink_to(secret)
            except OSError:
                self.skipTest("symlinks are unavailable")
            with self.assertRaisesRegex(build.BuildError, "outside the checkout"):
                self.collect("*.exe")


def project_xml(framework):
    return (
        '\ufeff<?xml version="1.0" encoding="utf-8"?>'
        '<Project xmlns="http://schemas.microsoft.com/developer/msbuild/2003"><PropertyGroup>'
        f"<TargetFrameworkVersion>{framework}</TargetFrameworkVersion>"
        "</PropertyGroup></Project>"
    ).encode()


def solution_text(*projects):
    lines = [f'Project("{{FAE0}}") = "P", "{path}", "{{658C}}"\r\nEndProject' for path in projects]
    return "\ufeff\r\n" + "\r\n".join(lines)


def nupkg(framework, omit=None):
    prefix = f"build/.NETFramework/{framework}/"
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        archive.writestr("build/package.targets", "")
        for name in ("mscorlib.dll", "RedistList/FrameworkList.xml"):
            if name != omit:
                archive.writestr(prefix + name, "data")
    return stream.getvalue()


@contextlib.contextmanager
def fake_nuget(packages, corrupt=False):
    """Serve in-memory packages by URL, pinned to their real hashes unless corrupt."""
    urls = {}
    pins = {}
    for framework, content in packages.items():
        package = build.REFERENCE_PACKAGES[framework][0]
        urls[f"https://api.nuget.org/v3-flatcontainer/{package}/1.0.3/{package}.1.0.3.nupkg"] = (
            content
        )
        digest = "0" * 64 if corrupt else hashlib.sha256(content).hexdigest()
        pins[framework] = (package, digest)

    def urlopen(url, timeout):
        return io.BytesIO(urls[url])

    with (
        mock.patch.dict(build.REFERENCE_PACKAGES, pins),
        mock.patch.object(build.urllib.request, "urlopen", side_effect=urlopen) as opened,
        mock.patch.object(build, "log"),
    ):
        yield opened


class ReferenceAssemblyTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.checkout = self.root / "source"
        self.references = self.root / "references"

    def properties(self, *frameworks):
        names = [f"P{index}" for index in range(len(frameworks))]
        for name, framework in zip(names, frameworks, strict=True):
            self.write(f"source/{name}/{name}.csproj", project_xml(framework))
        text = solution_text(*(f"{name}\\{name}.csproj" for name in names))
        solution = self.write("source/App.sln", text.encode())
        return build.reference_properties(solution, self.checkout, self.references)

    def test_selects_package_from_project_framework(self):
        root = f"/p:TargetFrameworkRootPath={self.references / 'build'}{os.sep}"
        for framework, expected in (
            ("v3.5", [root, "/p:BypassFrameworkInstallChecks=true"]),
            ("v4.0", [root]),
        ):
            with self.subTest(framework=framework):
                with fake_nuget({framework: nupkg(framework)}) as opened:
                    self.assertEqual(self.properties(framework), expected)
                opened.assert_called_once()
                directory = self.references / "build" / ".NETFramework" / framework
                self.assertTrue((directory / "mscorlib.dll").is_file())
                self.assertTrue((directory / "RedistList" / "FrameworkList.xml").is_file())

    def test_both_frameworks_share_one_root(self):
        with fake_nuget({name: nupkg(name) for name in ("v3.5", "v4.0")}) as opened:
            self.properties("v4.0", "v3.5", "v4.0")
        self.assertEqual(opened.call_count, 2)
        installed = (self.references / "build" / ".NETFramework").iterdir()
        self.assertEqual({path.name for path in installed}, {"v3.5", "v4.0"})

    def test_installed_targeting_packs_need_no_download(self):
        with fake_nuget({}) as opened:
            self.assertEqual(self.properties("v4.8"), [])
        opened.assert_not_called()

    def test_rejects_mixing_packaged_and_installed_frameworks(self):
        with fake_nuget({}), self.assertRaisesRegex(build.BuildError, "mixes v3.5 with v4.8"):
            self.properties("v4.8", "v3.5")

    def test_rejects_bad_packages(self):
        good = nupkg("v4.0")
        for content, corrupt, message in (
            (good, True, "SHA-256 is .*, expected 0{64}"),
            (nupkg("v4.0", omit="mscorlib.dll"), False, "missing mscorlib.dll for v4.0"),
        ):
            with self.subTest(message=message), fake_nuget({"v4.0": content}, corrupt):
                with self.assertRaisesRegex(build.BuildError, message):
                    self.properties("v4.0")
                self.assertEqual(
                    corrupt, not (self.references / "build").exists(), "extracted before verifying"
                )
                build.shutil.rmtree(self.references)

    def test_download_failure(self):
        with fake_nuget({}) as opened:
            opened.side_effect = urllib.error.URLError("offline")
            with self.assertRaisesRegex(build.BuildError, "cannot download .*net40.*offline"):
                self.properties("v4.0")

    def test_rejects_projects_outside_checkout_or_malformed(self):
        self.write("outside.csproj", project_xml("v4.0"))
        self.write("source/bad.csproj", b"<Project>")
        for project, message in (
            ("..\\outside.csproj", "not found in the checkout"),
            ("missing.csproj", "not found in the checkout"),
            ("bad.csproj", "cannot parse bad.csproj"),
        ):
            with self.subTest(project=project):
                solution = self.write("source/App.sln", solution_text(project).encode())
                with self.assertRaisesRegex(build.BuildError, message):
                    build.target_frameworks(solution, self.checkout)


class BuildToolTests(TempDirTestCase):
    """Exercise build_tool with git and MSBuild replaced at the subprocess boundary."""

    def setUp(self):
        super().setUp()
        self.calls = []
        self.head = REF
        self.solution = "Example.sln"
        self.framework = "v4.8"
        self.failing = None
        environment = {
            "GITHUB_TOKEN": "secret",
            "gh_token": "secret",
            "GIT_DIR": "/elsewhere",
            "GITHUB_ENV": "/workflow/env",
        }
        for patcher in (
            mock.patch.dict(os.environ, environment),
            mock.patch.object(build.subprocess, "run", self.fake_run),
            mock.patch.object(build.shutil, "which", lambda name: f"/tools/{name}"),
            mock.patch.object(build, "log"),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def fake_run(self, command, *, cwd, env, **kwargs):
        self.assertIsInstance(command, list)
        self.assertNotIn("shell", kwargs)
        self.calls.append((command, cwd, env))
        if self.failing and self.failing in command:
            raise subprocess.CalledProcessError(7, command)
        if "checkout" in command:
            (cwd / self.solution).write_text(solution_text("Example.csproj"), encoding="utf-8")
            (cwd / "Example.csproj").write_bytes(project_xml(self.framework))
        if command[0] == "/tools/msbuild":
            outdir = next((arg.removeprefix("/p:OutDir=") for arg in command if arg.startswith("/p:OutDir=")), None)
            target = (Path(outdir) if outdir else cwd / "Example/bin/Release") / "Example.exe"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"binary")
        stdout = f"{self.head}\n" if "rev-parse" in command else None
        return subprocess.CompletedProcess(command, 0, stdout)

    def build(self):
        (tool,) = parse(entry())
        return build.build_tool(tool, self.root / "artifacts")

    def test_writes_artifacts_manifest_and_checksums(self):
        destination = self.build()
        self.assertEqual(destination, self.root / "artifacts" / "Example")
        self.assertEqual((destination / "Example.exe").read_bytes(), b"binary")
        digest = hashlib.sha256(b"binary").hexdigest()
        self.assertEqual(
            json.loads((destination / "manifest.json").read_text()),
            {
                "tool": "Example",
                "repository": "https://github.com/owner/Example",
                "ref": REF,
                "artifacts": [
                    {
                        "name": "Example.exe",
                        "source": "Example/bin/Release/Example.exe",
                        "size": 6,
                        "sha256": digest,
                    }
                ],
            },
        )
        self.assertEqual(
            (destination / "SHA256SUMS").read_bytes(), f"{digest}  Example.exe\n".encode()
        )

    def test_fetches_the_pin_anonymously_and_cleans_up(self):
        self.build()
        git_calls = [call for call in self.calls if call[0][0] == "/tools/git"]
        fetch = next(command for command, _, _ in git_calls if "fetch" in command)
        self.assertEqual(fetch[-3:], ["--", "https://github.com/owner/Example", REF])
        for command, _, env in git_calls:
            self.assertIn("credential.helper=", command)
            self.assertEqual(env["GIT_TERMINAL_PROMPT"], "0")
        for _, cwd, env in self.calls:
            self.assertFalse({"GITHUB_TOKEN", "gh_token", "GIT_DIR", "GITHUB_ENV"} & env.keys())
            self.assertFalse(cwd.exists())

    def test_msbuild_receives_reference_assemblies_outside_the_checkout(self):
        self.framework = "v3.5"
        with fake_nuget({"v3.5": nupkg("v3.5")}):
            self.build()
        command, checkout, _ = self.calls[-1]
        references = checkout.parent / "references" / "build"
        self.assertIn(f"/p:TargetFrameworkRootPath={references}{os.sep}", command)
        self.assertIn("/p:BypassFrameworkInstallChecks=true", command)
        self.assertFalse(references.exists())

    def test_variants_are_built_into_separate_output_folders(self):
        (tool,) = parse(entry(
            output="Example.exe",
            targets=[{"framework": "v4.7", "platform": "Any CPU"},
                     {"framework": "v4.8", "platform": "x86"}],
        ))
        with mock.patch.object(build, "reference_properties", return_value=[]):
            destination = build.build_tool(tool, self.root / "artifacts")
        self.assertEqual((destination / "NetFramework_4.7_Any" / "Example.exe").read_bytes(), b"binary")
        self.assertEqual((destination / "NetFramework_4.7_x86" / "Example.exe").read_bytes(), b"binary")
        manifest = json.loads((destination / "manifest.json").read_text())
        self.assertEqual({record["folder"] for record in manifest["artifacts"]},
                         {"NetFramework_4.7_Any", "NetFramework_4.7_x86"})
        self.assertEqual(len((destination / "SHA256SUMS").read_text().splitlines()), 2)
        msbuild = [command for command, _, _ in self.calls if command[0] == "/tools/msbuild"]
        self.assertTrue(all(any(arg.startswith("/p:OutputPath=") for arg in command) for command in msbuild))

    def test_failures_stop_before_writing_output(self):
        for attribute, value, message in (
            ("head", "f" * 40, "HEAD is"),
            ("solution", "Other.sln", "solution 'Example.sln' not found"),
            ("failing", "fetch", "exit code 7: /tools/git"),
            ("failing", "/t:Build", "exit code 7: /tools/msbuild"),
        ):
            with self.subTest(message=message), mock.patch.object(self, attribute, value):
                with self.assertRaisesRegex(build.BuildError, message):
                    self.build()
                self.assertFalse((self.root / "artifacts").exists())

    def test_refuses_existing_output_and_missing_toolchain(self):
        with (
            mock.patch.object(build.shutil, "which", return_value=None),
            self.assertRaisesRegex(build.BuildError, "not found on PATH"),
        ):
            self.build()
        self.write("artifacts/Example/stale.exe")
        with self.assertRaisesRegex(build.BuildError, "already exists"):
            self.build()
        self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main()
