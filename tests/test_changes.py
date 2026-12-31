import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import build
import changes

REF = "a" * 40
NEW = "b" * 40


def tool(name="Example", **overrides):
    return build.parse_config({"version": 1, "tools": [{
        "name": name, "repository": "https://github.com/owner/Example", "ref": REF,
        "solution": "Example.csproj", "artifacts": ["**/Example.exe"], **overrides,
    }]})[0]


class ChangeTests(unittest.TestCase):
    def test_detects_only_changed_tracked_tools(self):
        tools = [tool(), tool("Historical", track=False), tool("Disabled", enabled=False),
                 tool("Changed", branch="2.X")]
        calls = []

        def fetch(repository, branch):
            calls.append((repository, branch))
            return NEW if branch == "2.X" else REF

        self.assertEqual(changes.detect(tools, fetch), {"Changed": NEW})
        self.assertEqual(calls, [("https://github.com/owner/Example", None),
                                 ("https://github.com/owner/Example", "2.X")])

    def test_unreadable_upstream_skips_only_that_tool(self):
        def fetch(repository, branch):
            if branch == "gone":
                raise build.BuildError("HTTP Error 404: Not Found")
            return NEW

        gone = tool("Gone", branch="gone")
        self.assertEqual(changes.detect([gone, tool()], fetch), {"Example": NEW})
        with self.assertRaisesRegex(build.BuildError, "could not read any"):
            changes.detect([gone], fetch)

    def test_push_builds_only_changed_build_settings(self):
        previous = [tool(), tool("Edited"), tool("Noted"), tool("Enabled", enabled=False)]
        current = [tool(), tool("Edited", ref=NEW), tool("Noted", note="text", track=False),
                   tool("Enabled"), tool("Added"), tool("Off", enabled=False)]
        self.assertEqual(changes.config_changes(current, previous),
                         {"Edited": NEW, "Enabled": REF, "Added": REF})
        self.assertEqual(len(changes.config_changes(current, None)), 5)

    def test_empty_changes_produce_empty_matrix(self):
        self.assertEqual(changes.matrix({}), {"include": []})

    def test_changes_file_and_config_update(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = root / "config.yaml"
            config.write_text(json.dumps({"version": 1, "tools": [{
                "name": "Example", "repository": "https://github.com/owner/Example",
                "ref": REF, "solution": "Example.csproj", "artifacts": ["**/Example.exe"],
            }]}))
            state = root / "changes.json"
            state.write_text(json.dumps({"changes": {"Example": NEW}}))
            self.assertEqual(changes.read_changes(state), {"Example": NEW})
            changes.apply_changes(config, changes.read_changes(state))
            self.assertEqual(build.load_config(config)[0].ref, NEW)

    def test_rejects_unknown_or_untracked_changes(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = Path(temporary) / "config.yaml"
            config.write_text(json.dumps({"version": 1, "tools": [{
                "name": "Example", "repository": "https://github.com/owner/Example",
                "ref": REF, "solution": "Example.csproj", "artifacts": ["**/Example.exe"],
                "track": False,
            }]}))
            with self.assertRaisesRegex(build.BuildError, "not a tracked tool"):
                changes.apply_changes(config, {"Example": NEW})


if __name__ == "__main__":
    unittest.main()
