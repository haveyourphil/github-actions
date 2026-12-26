"""Exercise the actual composite shell steps without cloud or registry access."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml


def invoke(action, mock, **env):
    metadata = yaml.safe_load(Path(action, "action.yml").read_text())
    step = metadata["runs"]["steps"][-1]
    assert step["shell"] == "bash"
    return subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", mock + "\n" + step["run"]],
        env={"PATH": os.environ["PATH"], **env},
        capture_output=True, text=True, check=False,
    )


class ReleaseTests(unittest.TestCase):
    def publish(self, tags):
        return invoke(
            "docker-publish", 'docker() { echo "$@"; }',
            IMAGE="candidate:ci", GITHUB_REPOSITORY="Org/App", TAGS=tags,
        )

    def test_publish_the_same_local_image(self):
        tags = ["ghcr.io/org/app:latest", "ghcr.io/org/app:sha-0123"]
        result = self.publish("\n".join(tags))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            *["tag candidate:ci " + tag for tag in tags],
            *["push " + tag for tag in tags],
        ])

    def test_invalid_destination_stops_all_pushes(self):
        for tags in ("", "ghcr.io/org/app:ok\nghcr.io/org/app-other:bad", "example.com/org/app:x"):
            with self.subTest(tags=tags):
                result = self.publish(tags)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("push ", result.stdout)

    def test_scheduled_refresh(self):
        mock = """
terraform() {
    if [[ "$1" == state ]]; then
        echo "$RESOURCE"
        return "$STATE_STATUS"
    fi
    echo "$1"
}
"""
        for resource, status, deploy in [('lambda.service', '0', True),
                                         ('', '0', False), ('lambda.service', '1', False)]:
            with tempfile.TemporaryDirectory() as tmp:
                result = invoke('terraform-deploy', mock, RESOURCE=resource, STATE_STATUS=status,
                                REQUIRE_RESOURCE='lambda.service', RUNNER_TEMP=tmp)
                self.assertEqual(result.returncode, int(status))
                self.assertEqual('apply' in result.stdout.splitlines(), deploy)

    def test_plan_lifecycle(self):
        mock = """
terraform() {
    echo "$@"
    if [[ "$1" == plan ]]; then return "$PLAN_STATUS"; fi
    if [[ "$1" == apply ]]; then return "$APPLY_STATUS"; fi
    return 0
}
"""
        for plan, apply in ((0, 0), (1, 0), (0, 1)):
            with self.subTest(plan=plan, apply=apply), tempfile.TemporaryDirectory() as tmp:
                result = invoke("terraform-deploy", mock, RUNNER_TEMP=tmp,
                                PLAN_STATUS=str(plan), APPLY_STATUS=str(apply))
                self.assertEqual(result.returncode, plan or apply, result.stderr)
                lines = result.stdout.splitlines()
                self.assertTrue(lines[0].startswith("init "))
                self.assertTrue(lines[1].startswith("plan "))
                path = lines[1].split("-out=")[1]
                self.assertEqual(Path(path).parent, Path(tmp))
                if plan:
                    self.assertEqual(len(lines), 2)
                else:
                    self.assertTrue(lines[2].startswith("apply "))
                    self.assertTrue(lines[2].endswith(" " + path))
                self.assertFalse(Path(path).exists())


if __name__ == "__main__":
    unittest.main()
