# GitHub Actions

Consumers track this repository at `@main`. Pin all external actions and workflows to full commit SHAs. Check out the caller with persist-credentials disabled first. Keep triggers, runner selection and secrets in the calling project. Use read-only pull request jobs and grant write permissions only to trusted releases.

| Component | Contract |
| --- | --- |
| terraform-validate | Requires a provider lockfile. Defaults to infrastructure. Caches providers, checks formatting and validates without the backend. Set tests to true for mocked plans only. |
| terraform-deploy | Run after validation in the same job. Supply aws-role and aws-region, grant id-token write and pass provider credentials only to this step. Reinitialises the backend and applies a temporary plan. |
| docker-build | Loads one platform into Docker with BuildKit caching. Defaults to candidate:ci on linux/amd64. |
| docker-scan | Checks the local image for fixable high and critical vulnerabilities. Defaults to blocking. |
| docker-publish | Supply a packages write token and newline-separated GHCR tags for this repository. Pushes the local image without rebuilding. |
| python-test | Supply python-version and optionally requirements. Runs pytest. |
| node-test | Supply node-version. Optional ignore-scripts applies to installation only. Optional typecheck runs before npm test. |
| workflow-lint | Checks workflow syntax, references and permissions. Uses Go and system Python 3 with PyYAML on Ubuntu. |
| .github/workflows/homeassistant-validate.yml | Call as a job with domain. Runs Hassfest, HACS and exact release tag checks. Keep integration-specific test matrices in the caller. |

## Example

These steps run in one Linux job.

~~~yaml
steps:
  - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1
    with:
      persist-credentials: false
  - uses: haveyourphil/github-actions/docker-build@main
  - uses: haveyourphil/github-actions/docker-scan@main
~~~

## Maintenance

Test runs on pull requests and main. Fixtures never publish or apply infrastructure. Test compatible changes before merging. Every merge can affect the next consumer run. Keep self-hosted runners and cloud credentials off pull requests. Review dependency updates before merging. See [repository safeguards](docs/safeguards.md).

## Manual Terraform teardown

Call `.github/workflows/terraform-destroy.yml` from a manual workflow on main. Grant contents read and id-token write. Supply aws-region and the aws-role secret, plus an optional provider-env JSON secret with provider credentials and TF_VAR_ values. The runner needs Python 3. The job checks out the caller, optionally runs its local .github/actions/prepare-destroy action, then targets infrastructure in the default workspace. It shares the production concurrency group with deployment.

1. Leave confirmation blank. Review the deletion addresses in the run summary. This is the entire managed stack, including persistent storage.
2. Check backups and stop any automatic redeployment. Copy the complete DESTROY line into a fresh run on main. Do not use the rerun button.
3. A new destroy plan must match the repository, commit and reviewed resource snapshots. Only that saved plan is applied. If the plan changes, preview again. Plan files are temporary and never uploaded.

A later normal deployment can recreate resources. For scheduled deployments set the terraform-deploy input require-resource to an existing managed resource address to skip refreshes after teardown. State lookup errors fail the job.
