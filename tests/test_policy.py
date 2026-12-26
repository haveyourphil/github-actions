"""Protect the published interface used by consumers tracking main."""
import json
from pathlib import Path
import sys
import unittest

import yaml

sys.path.insert(0, str(Path("workflow-lint").resolve()))
from policy import violations


def interface(path):
    data = yaml.load(Path(path).read_text(), Loader=yaml.BaseLoader)
    source = data.get("on", {}).get("workflow_call", data)
    result = {"outputs": sorted(source.get("outputs", {}))}
    for section in ("inputs", "secrets"):
        result[section] = {
            name: {k: spec[k] for k in ("type", "required", "default") if k in spec}
            for name, spec in source.get(section, {}).items()
        }
    return result


class Contracts(unittest.TestCase):
    def test_compatible(self):
        for path, baseline in json.loads(Path("tests/interfaces.json").read_text()).items():
            with self.subTest(path=path):
                current = interface(path)
                self.assertTrue(set(baseline["outputs"]) <= set(current["outputs"]))
                for section in ("inputs", "secrets"):
                    for key, spec in baseline[section].items():
                        self.assertEqual(current[section][key], spec, key)
                    for key in current[section].keys() - baseline[section].keys():
                        self.assertNotEqual(current[section][key].get("required"), "true", key)

    def test_policy(self):
        def check(ref):
            return list(violations({"runs": {"steps": [{"uses": ref}]}}))
        self.assertFalse(check("./local"))
        self.assertFalse(check("haveyourphil/github-actions/docker-build@main"))
        self.assertFalse(check("someone/action@" + "a" * 40))
        self.assertTrue(check("haveyourphil/github-actions-fork/tool@main"))
        self.assertTrue(check("actions/checkout@" + "a" * 40))
        self.assertTrue(check("someone/action@v2"))
        self.assertTrue(check("haveyourphil/github-actions/docker-build@other"))
        self.assertTrue(list(violations({"jobs": {"publish": {"secrets": "inherit"}}, "permissions": {}})))


if __name__ == "__main__":
    unittest.main()
