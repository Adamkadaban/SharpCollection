import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import build

REF = "a" * 40


def tool(**overrides):
    return build.parse_config({"version": 1, "tools": [{
        "name": "Example", "repository": "https://github.com/owner/Example",
        "ref": REF, "solution": "Example.csproj", "artifacts": ["**/Example.exe"],
        "targets": [{"framework": "v4.0", "platform": "Any CPU"},
                    {"framework": "v4.8", "platform": "x86"}],
        **overrides,
    }]})[0]


class VariantTests(unittest.TestCase):
    def test_folder_mapping_matches_publication_layout(self):
        self.assertEqual(tool().targets[0].folder, "NetFramework_4.0_Any")
        self.assertEqual(tool().targets[1].folder, "NetFramework_4.7_x86")

    def test_disabled_tools_stay_in_catalog_but_not_matrix(self):
        disabled = tool(enabled=False, note="source removed")
        self.assertEqual(json.loads(build.matrix_json([disabled])), {"include": []})
        self.assertFalse(disabled.enabled)

    def test_build_passes_target_framework_and_platform(self):
        current = tool()
        command = build.build_command(current, Path("Example.csproj"), "msbuild", target=current.targets[1])
        self.assertIn("/p:TargetFrameworkVersion=v4.8", command)
        self.assertIn("/p:PlatformTarget=x86", command)
        self.assertIn("/p:Platform=x86", command)

    def test_project_restore_uses_nearest_solution_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            project = root / "nested" / "Example.csproj"
            project.parent.mkdir()
            (root / "Example.sln").touch()
            command = build.build_command(tool(), project, "msbuild")
            self.assertIn(f"/p:SolutionDir={root}{build.os.sep}", command)

    def test_csc_uses_only_managed_explicit_references(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "Example.cs"
            source.write_text("using System;\nusing System.IO;\nusing Microsoft.Win32;\n")
            refs = root / "references" / "build" / ".NETFramework" / "v4.0"
            refs.mkdir(parents=True)
            for name in ("mscorlib.dll", "System.dll", "System.Core.dll",
                         "System.EnterpriseServices.Thunk.dll", "System.EnterpriseServices.dll"):
                (refs / name).touch()
            current = tool(toolchain="csc", solution="Example.cs")
            command = build.csc_command(current, current.targets[0], source, "csc", root,
                                        root / "references")
            self.assertIn(f"/reference:{refs / 'System.dll'}", command)
            self.assertNotIn(f"/reference:{refs / 'System.EnterpriseServices.Thunk.dll'}", command)
            self.assertNotIn(f"/reference:{refs / 'System.EnterpriseServices.dll'}", command)

    def test_duplicate_output_folders_rejected(self):
        with self.assertRaisesRegex(build.ConfigError, "duplicate output folder"):
            tool(targets=[{"framework": "v4.7", "platform": "x64"},
                          {"framework": "v4.8", "platform": "x64"}])

    def test_rejects_unsafe_output_names(self):
        with self.assertRaisesRegex(build.ConfigError, "basename"):
            tool(output="dir/outside.exe")

    def test_target_can_pin_an_independent_historical_source(self):
        current = tool(targets=[{
            "framework": "v4.5.2", "platform": "Any CPU",
            "repository": "https://github.com/owner/Historical",
            "ref": "b" * 40, "solution": "Historical.csproj",
        }])
        self.assertEqual(current.targets[0].ref, "b" * 40)
        self.assertEqual(current.targets[0].folder, "NetFramework_4.5_Any")

    def test_framework_override_edits_only_the_main_project(self):
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary) / "Example.csproj"
            project.write_text("<Project><TargetFrameworkVersion>v4.0</TargetFrameworkVersion></Project>")
            self.assertTrue(build.set_project_framework(project, "v4.7"))
            self.assertIn("<TargetFrameworkVersion>v4.7</TargetFrameworkVersion>", project.read_text())

    def test_clones_anycpu_configuration_for_platform_specific_builds(self):
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary) / "Example.csproj"
            project.write_text(
                '<Project><TargetFrameworkVersion>v4.0</TargetFrameworkVersion>'
                '<PropertyGroup Condition="\'$(Configuration)|$(Platform)\' == \'Release|AnyCPU\'">'
                '<DefineConstants>FEATURE</DefineConstants></PropertyGroup></Project>'
            )
            self.assertTrue(build.set_project_framework(project, "v4.7", "x64"))
            self.assertTrue(build.set_project_framework(project, "v4.7", "x86"))
            text = project.read_text()
            self.assertIn("Release|AnyCPU", text)
            self.assertIn("Release|x64", text)
            self.assertIn("Release|x86", text)
            self.assertEqual(text.count("<DefineConstants>FEATURE</DefineConstants>"), 3)

    def test_generates_packages_config_from_project_hints(self):
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary) / "Example.csproj"
            project.write_text(
                '<Project><TargetFrameworkVersion>v4.0</TargetFrameworkVersion>'
                '<HintPath>..\\packages\\TaskScheduler.2.8.11\\lib\\net40\\Microsoft.Win32.TaskScheduler.dll</HintPath>'
                '<Import Project="..\\packages\\Fody.4.2.1\\build\\Fody.targets" /></Project>'
            )
            build.ensure_packages_config(project)
            manifest = (project.parent / "packages.config").read_text()
            self.assertIn('id="TaskScheduler" version="2.8.11"', manifest)
            self.assertIn('id="Fody" version="4.2.1"', manifest)

    def test_dependency_frameworks_include_classic_project_references(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "Dependency").mkdir()
            main = root / "Main.csproj"
            main.write_text('<Project><TargetFrameworkVersion>v4.6.2</TargetFrameworkVersion><ItemGroup><ProjectReference Include="Dependency/Dependency.csproj" /></ItemGroup></Project>')
            (root / "Dependency" / "Dependency.csproj").write_text(
                "<Project><TargetFrameworks>netstandard2.0;net40</TargetFrameworks></Project>"
            )
            self.assertEqual(build.dependency_frameworks(main, root), {"v4.0"})

    def test_adds_missing_framework_references(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            project = root / "Main.csproj"
            project.write_text("<Project><ItemGroup><Reference Include=\"System\" /></ItemGroup></Project>")
            refs = root / "references" / "build" / ".NETFramework" / "v4.7.2" / "Facades"
            refs.mkdir(parents=True)
            (refs / "System.Runtime.InteropServices.RuntimeInformation.dll").touch()
            build.ensure_references(project, ("System.Runtime.InteropServices.RuntimeInformation",),
                                    root / "references", "v4.7.2")
            text = project.read_text()
            self.assertIn('Reference Include="System.Runtime.InteropServices.RuntimeInformation"', text)
            self.assertIn("Facades", text)

    def test_reference_hint_paths_do_not_interpret_regex_escapes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            project = root / "Main.csproj"
            project.write_text("<Project></Project>")
            references = root / r"C:\Users" / "references"
            directory = references / "build" / ".NETFramework" / "v4.0"
            directory.mkdir(parents=True)
            (directory / "System.DirectoryServices.dll").touch()
            build.ensure_references(project, ("System.DirectoryServices",), references, "v4.0")
            self.assertIn(r"C:\Users", project.read_text())

    def test_prefers_merged_output_when_both_names_exist(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "ILMerge").mkdir()
            (root / "Example.exe").touch()
            (root / "ILMerge" / "Example.exe").touch()
            result = build.collect_artifacts(tool(output="Example.exe"), root, root, strict=True)
            self.assertEqual(result, [root / "ILMerge" / "Example.exe"])


if __name__ == "__main__":
    unittest.main()
