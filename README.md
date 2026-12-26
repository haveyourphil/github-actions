# GitHub Actions

Pin consumers to a full commit SHA. Check out the caller with persist-credentials disabled first. Keep triggers, runner selection and secrets in the calling project. Use read-only pull request jobs and grant write permissions only to trusted releases.

| Component | Contract |
| --- | --- |
| terraform-validate | Requires a provider lockfile. Defaults to infrastructure. Caches providers, checks formatting and validates without the backend. Set tests to true for mocked plans only. |
| terraform-deploy | Run after validation in the same job. Supply aws-role and aws-region, grant id-token write and pass provider credentials only to this step. Reinitialises the backend and applies a temporary plan. |
| docker-build | Loads one platform into Docker with BuildKit caching. Defaults to candidate:ci on linux/amd64. |
| docker-scan | Checks the local image for fixable high and critical vulnerabilities. Defaults to blocking. |
| docker-publish | Supply a packages write token and newline-separated GHCR tags for this repository. Pushes the local image without rebuilding. |
| python-test | Supply python-version and optionally requirements. Runs pytest. |
| node-test | Supply node-version. Optional ignore-scripts applies to installation only. Optional typecheck runs before npm test. |
| workflow-lint | Requires Go and checks workflow syntax with actionlint. |
| .github/workflows/homeassistant-validate.yml | Call as a job with domain. Runs Hassfest, HACS and exact release tag checks. Keep integration-specific test matrices in the caller. |

## Example

Replace FULL_SHA with a reviewed commit. These steps run in one Linux job.

~~~yaml
steps:
  - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1
    with:
      persist-credentials: false
  - uses: haveyourphil/github-actions/docker-build@FULL_SHA
  - uses: haveyourphil/github-actions/docker-scan@FULL_SHA
~~~

## Maintenance

Test runs on pull requests and main. Fixtures never publish or apply infrastructure. Validate deployment changes in a consumer before rolling out the new pin. Keep self-hosted runners and cloud credentials off pull requests. Review dependency changes before updating consumer pins.
