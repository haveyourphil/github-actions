"""Exercise the reusable job without network, cloud credentials or real Terraform."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml


WORKFLOW = yaml.safe_load(Path('.github/workflows/terraform-destroy.yml').read_text())
SCRIPT = WORKFLOW['jobs']['destroy']['steps'][-1]['run']
FAKE = """#!/usr/bin/env python3
import json, os, pathlib, sys
args = sys.argv[1:]
with open(os.environ['HISTORY'], 'a') as f:
    print(json.dumps(args), file=f)
if os.environ.get('FAIL') == args[0]:
    sys.exit('sensitive failure')
if args[0] == 'plan':
    assert '-destroy' in args
    pathlib.Path(args[-1].split('=', 1)[1]).write_text('private plan')
if args[0] == 'show':
    print(os.environ['FIXTURE'])
if args[0] == 'apply':
    assert pathlib.Path(args[-1]).read_text() == 'private plan'
"""


class Destroy(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        binary = self.root / 'terraform'
        binary.write_text(FAKE)
        binary.chmod(0o700)
        self.history = self.root / 'commands'
        self.summary = self.root / 'summary'
        self.change = dict(mode='managed', address='example.item',
                           change=dict(actions=['delete'], before={'id': 'private-id'}))

    def invoke(self, confirmation='', ok=True, **overrides):
        self.history.write_text('')
        self.summary.write_text('')
        env = dict(PATH=str(self.root) + os.pathsep + os.environ['PATH'],
                   GITHUB_EVENT_NAME='workflow_dispatch', GITHUB_REF='refs/heads/main',
                   GITHUB_RUN_ATTEMPT='1', GITHUB_REPOSITORY='example/infra', GITHUB_SHA='abc',
                   CONFIRMATION=confirmation, PROVIDER_ENV='{"TF_VAR_example":"ok"}',
                   RUNNER_TEMP=str(self.root), HISTORY=str(self.history),
                   GITHUB_STEP_SUMMARY=str(self.summary),
                   FIXTURE=json.dumps({'resource_changes': [self.change]}))
        env.update(overrides)
        result = subprocess.run([sys.executable, '-c', SCRIPT], env=env, text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        output = self.summary.read_text()
        self.assertNotIn('private-id', output + result.stdout + result.stderr)
        self.assertNotIn('sensitive failure', result.stderr)
        calls = [json.loads(line) for line in self.history.read_text().splitlines()]
        self.assertFalse(list(self.root.rglob('*.tfplan')))
        if ok and confirmation:
            self.assertEqual([c[0] for c in calls], ['init', 'plan', 'show', 'apply'])
            self.assertEqual(calls[1][-1], '-out=' + calls[-1][-1])
        else:
            self.assertNotIn('apply', [c[0] for c in calls])
        return output

    def test_review_and_confirm(self):
        token = self.invoke().strip().splitlines()[-1].strip()
        self.assertTrue(token.startswith('DESTROY example/infra '))
        self.invoke(token)
        self.invoke('yes', False)
        self.invoke(token, False, GITHUB_SHA='other')
        self.invoke(token, False, GITHUB_REPOSITORY='other/infra')
        self.change['change']['before']['id'] = 'replacement'
        self.invoke(token, False)

    def test_refuse_unsafe_calls(self):
        for key, value in [('GITHUB_REF', 'refs/heads/feature'), ('GITHUB_EVENT_NAME', 'push'),
                           ('GITHUB_RUN_ATTEMPT', '2'), ('PROVIDER_ENV', '{"PATH":"bad"}')]:
            self.invoke(ok=False, **{key: value})
            self.assertEqual(self.history.read_text(), '')
        self.invoke(ok=False, FAIL='plan')
        self.invoke(ok=False, FIXTURE='{"complete": false}')
        self.invoke(FIXTURE='{}')
        self.change['change']['actions'] = ['create']
        self.invoke(ok=False)


if __name__ == '__main__':
    unittest.main()
