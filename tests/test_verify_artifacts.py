import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import build
import verify_artifacts

GOOD = "a" * 64
FAKE = "b" * 64


class ArtifactOriginTests(unittest.TestCase):
    def verify(self, artifacts, conclusion="success"):
        jobs = [{"id": 1, "name": "Build Rubeus", "conclusion": conclusion},
                {"id": 2, "name": "Build Evil", "conclusion": "success"},
                {"id": 3, "name": "Attest Rubeus", "conclusion": "success"}]
        notes = {1: GOOD, 2: FAKE, 3: FAKE}
        return verify_artifacts.verify(
            [{"name": name, "digest": digest and f"sha256:{digest}"} for name, digest in artifacts],
            jobs, lambda job: [{"title": "artifact-digest", "message": notes[job]},
                               {"title": "other", "message": "c" * 64}],
        )

    def test_accepts_artifacts_from_their_own_jobs(self):
        self.assertEqual(self.verify([("Rubeus", GOOD), ("Evil", FAKE), ("build-plan", None)]), 2)

    def test_rejects_artifacts_not_reported_by_their_own_job(self):
        for artifact in [("Rubeus", FAKE), ("Rubeus", "c" * 64), ("Rubeus", None), ("Unbuilt", FAKE)]:
            with self.subTest(artifact), self.assertRaisesRegex(build.BuildError, "does not match"):
                self.verify([artifact])

    def test_rejects_artifact_of_failed_build(self):
        with self.assertRaisesRegex(build.BuildError, "does not match"):
            self.verify([("Rubeus", GOOD)], conclusion="failure")


if __name__ == "__main__":
    unittest.main()
