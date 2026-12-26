"""Check the checked-out workflows and composite manifests without executing them."""
from pathlib import Path
import re
import sys

import yaml


def documents():
    yield from Path(".github/workflows").glob("*.y*ml")
    for pattern in ("action.yml", "action.yaml"):
        yield from Path(".github/actions").rglob(pattern)
        yield from Path(".").glob("*/" + pattern)
        if Path(pattern).exists():
            yield Path(pattern)


def violations(data):
    if "jobs" in data:
        # BaseLoader keeps "on" and "off" as literal keys.
        if "pull_request_target" in (data.get("on") or {}):
            yield "privileged pull request trigger"
        permissions = data.get("permissions")
        if not isinstance(permissions, dict) or any(
            level not in ("read", "none") for level in permissions.values()
        ):
            yield "set explicit read-only workflow permissions and scope writes to jobs"
    for job in list(data.get("jobs", {}).values()) + [data.get("runs", {})]:
        if job.get("secrets") == "inherit":
            yield "pass named secrets only"
        for step in [job, *job.get("steps", [])]:
            ref = step.get("uses", "")
            if not ref or ref.startswith("./"):
                continue
            name, _, revision = ref.partition("@")
            if name.startswith("haveyourphil/github-actions/"):
                if revision != "main":
                    yield "shared action must track main"
            elif not re.fullmatch(r"[0-9a-f]{40}", revision):
                yield "pin third-party references to full commit SHAs"
            if name.lower() == "actions/checkout" and (
                step.get("with", {}).get("persist-credentials", "").lower() != "false"
            ):
                yield "disable checkout credential persistence"


if __name__ == "__main__":
    errors = 0
    for path in sorted(set(documents())):
        for reason in violations(yaml.load(path.read_text(), Loader=yaml.BaseLoader)):
            print(f"{path}: {reason}")
            errors += 1
    sys.exit(bool(errors))
