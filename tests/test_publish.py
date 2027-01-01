import hashlib
import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import build
import publish


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.artifacts = self.root / "artifacts"
        self.artifacts.mkdir()
        (self.repo / "config.yaml").write_text(json.dumps({
            "version": 1, "tools": [{
                "name": "Example", "repository": "https://github.com/owner/Example",
                "ref": "a" * 40, "solution": "Example.csproj", "artifacts": ["**/Example.exe"],
                "output": "Example.exe",
                "targets": [{"framework": "v4.7.2", "platform": "Any CPU"}],
            }],
        }))
        (self.repo / "README.md").write_text(
            "# Original\n\n<!-- catalog:start -->\nold\n<!-- catalog:end -->\n\nUnchanged\n"
        )

    def artifact(self, name="Example", content=b"binary", bad_hash=False):
        path = self.artifacts / name / name
        folder = path / "NetFramework_4.7_Any"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "Example.exe").write_bytes(content)
        sha = "0" * 64 if bad_hash else hashlib.sha256(content).hexdigest()
        (path / "manifest.json").write_text(json.dumps({
            "tool": name, "repository": "https://github.com/owner/Example", "ref": "a" * 40,
            "artifacts": [{"folder": "NetFramework_4.7_Any", "name": "Example.exe",
                           "sha256": sha, "size": len(content),
                           "repository": "https://github.com/owner/Example", "ref": "a" * 40}],
        }))
        (path / "SHA256SUMS").write_text(f"{sha}  NetFramework_4.7_Any/Example.exe\n")
        return path

    def test_publishes_and_is_idempotent(self):
        self.artifact()
        self.assertEqual(publish.publish(self.artifacts, self.repo), 1)
        output = self.repo / "NetFramework_4.7_Any" / "Example.exe"
        self.assertEqual(output.read_bytes(), b"binary")
        self.assertTrue((output.parent / "README.md").is_file())
        readme = (self.repo / "README.md").read_text()
        self.assertIn("`Example.exe`", readme)
        self.assertIn("Any", readme)
        self.assertIn("Unchanged", readme)
        self.assertEqual(publish.publish(self.artifacts, self.repo), 0)

    def test_rejects_artifact_claiming_another_tool(self):
        path = self.artifact()
        path.rename(path.with_name("Other"))
        path.parent.rename(self.artifacts / "Other")
        with self.assertRaisesRegex(build.BuildError, "claims to be 'Example'"):
            publish.publish(self.artifacts, self.repo)
        self.assertFalse((self.repo / "NetFramework_4.7_Any").exists())

    def test_ignores_extra_tool_inside_an_artifact(self):
        good = self.artifact()
        planted = good.parent / "Other"
        planted.mkdir()
        (planted / "manifest.json").write_text("not even JSON")
        self.assertEqual(publish.publish(self.artifacts, self.repo), 1)

    def test_rejects_artifact_without_its_own_directory(self):
        path = self.artifact()
        (path / "manifest.json").rename(path.parent / "manifest.json")
        with self.assertRaisesRegex(build.BuildError, "expected Example/manifest.json"):
            publish.publish(self.artifacts, self.repo)

    def test_rejects_wrong_hash_before_publishing(self):
        self.artifact(bad_hash=True)
        with self.assertRaisesRegex(build.BuildError, "checksum mismatch"):
            publish.publish(self.artifacts, self.repo)
        self.assertFalse((self.repo / "NetFramework_4.7_Any").exists())

    def test_rejects_unsafe_folders(self):
        path = self.artifact()
        manifest = path / "manifest.json"
        data = json.loads(manifest.read_text())
        data["artifacts"][0]["folder"] = "../outside"
        manifest.write_text(json.dumps(data))
        with self.assertRaisesRegex(build.BuildError, "invalid output folder"):
            publish.publish(self.artifacts, self.repo)

    def test_allows_historical_leading_underscore_binary(self):
        self.assertEqual(publish.checked_name("_RunasCs.exe"), "_RunasCs.exe")

    def test_readme_check_detects_stale_catalog(self):
        self.assertEqual(
            publish.main(["--repository", str(self.repo), "--readme-only", "--check"]), 1
        )
        self.assertEqual(publish.main(["--repository", str(self.repo), "--readme-only"]), 0)
        self.assertEqual(
            publish.main(["--repository", str(self.repo), "--readme-only", "--check"]), 0
        )

    def test_catalog_distinguishes_disabled_and_partial_platforms(self):
        tool, = build.load_config(self.repo / "config.yaml")
        enabled = replace(tool, note="Historical target.", aliases=("Alias.exe",))
        disabled = replace(tool, name="Archived", note=enabled.note, enabled=False)
        text = publish.catalog([enabled, disabled])
        self.assertIn("| Example <sup>1</sup> | &#10007; | &#10007; | &#10003; (Any) |", text)
        self.assertIn("| Archived <sup>1</sup> | &#10007; | &#10007; | Off |", text)
        self.assertEqual(text.count(enabled.note), 1)
        self.assertIn(f"]({tool.repository}): `Example.exe`, `Alias.exe`", text)

    def test_applies_upstream_changes_before_validating_artifacts(self):
        path = self.artifact()
        manifest = path / "manifest.json"
        data = json.loads(manifest.read_text())
        data["ref"] = "b" * 40
        for record in data["artifacts"]:
            record["ref"] = "b" * 40
        manifest.write_text(json.dumps(data))
        state = self.root / "changes.json"
        state.write_text(json.dumps({"changes": {"Example": "b" * 40}}))
        self.assertEqual(publish.publish(self.artifacts, self.repo, state), 1)
        self.assertEqual(build.load_config(self.repo / "config.yaml")[0].ref, "b" * 40)

    def test_failed_build_keeps_its_pinned_commit(self):
        config = self.repo / "config.yaml"
        data = json.loads(config.read_text())
        data["tools"].append({**data["tools"][0], "name": "Broken", "output": "Broken.exe"})
        config.write_text(json.dumps(data))
        path = self.artifact()
        manifest = path / "manifest.json"
        manifest.write_text(manifest.read_text().replace("a" * 40, "b" * 40))
        state = self.artifacts / "build-plan" / "changes.json"
        state.parent.mkdir()
        state.write_text(json.dumps({"changes": {"Example": "b" * 40, "Broken": "c" * 40}}))
        self.assertEqual(publish.publish(self.artifacts, self.repo, state), 1)
        refs = {tool.name: tool.ref for tool in build.load_config(config)}
        self.assertEqual(refs, {"Example": "b" * 40, "Broken": "a" * 40})

    def test_rejects_artifact_for_unchanged_tool(self):
        self.artifact()
        state = self.root / "changes.json"
        state.write_text(json.dumps({"changes": {"Broken": "c" * 40}}))
        with self.assertRaisesRegex(build.BuildError, "unchanged tools: Example"):
            publish.publish(self.artifacts, self.repo, state)


if __name__ == "__main__":
    unittest.main()
