import json
import sys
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

    def test_duplicate_output_folders_rejected(self):
        with self.assertRaisesRegex(build.ConfigError, "duplicate output folder"):
            tool(targets=[{"framework": "v4.7", "platform": "x64"},
                          {"framework": "v4.8", "platform": "x64"}])

    def test_rejects_unsafe_output_names(self):
        with self.assertRaisesRegex(build.ConfigError, "basename"):
            tool(output="dir/outside.exe")


if __name__ == "__main__":
    unittest.main()
