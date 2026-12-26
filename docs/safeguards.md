# Repository safeguards

This is a configuration checklist. The workflow checks in this repository do not enable GitHub account settings.

## One standard for public and private repositories

- Require a pull request to change main. Require the GitHub Actions check named **CI required** on the latest commit and require the branch to be up to date. Activate the rule after the check has run successfully. Confirm an intentionally failing PR cannot merge.
- Require resolved discussions. Block deletion and force pushes. Avoid permanent bypasses for bots and administrators. Use zero mandatory approvals for a single maintainer. Require one independent reviewer when there is a second maintainer, dismiss stale approvals and review workflow and infrastructure changes explicitly.
- Restrict creation of release tags to the release operator. Prevent moving or deleting published tags. Verify the release commit is reachable from main.
- Use a read-only default workflow token. Disable permission for Actions to create or approve pull requests. Never send write tokens or secrets to fork jobs. Require approval for outside contributors. Keep untrusted code on disposable hosted runners.
- Limit permitted actions to reviewed sources. Pin external actions to full commit SHAs. Allow only this shared repository to float at main. The workflow lint check enforces the reference convention on workflows and local composite actions. Do not enable a blanket SHA-only rule that blocks these shared composite actions.
- Enable the dependency graph, Dependabot alerts and security updates. Keep version updates configured for every applicable ecosystem. Enable secret scanning, push protection, dependency review and code scanning where supported. Review findings and rotate exposed secrets.
- Limit production deployments to main and authorised release tags. Configure environment restrictions before referencing the environment in jobs. Scope credentials to their jobs and environments. Check cloud trust policies before changing the OIDC subject. Keep deployment and teardown serialised. Separate preview credentials from production and restrict them to the preview target.
- Require explicit manual confirmation for destructive work. Use independent environment approval where available. Test recovery and keep backups separate from the deployment state.
- Enable account 2FA, periodically review collaborators, installed apps, runners, credentials and audit history, and remove stale access. Delete merged branches and keep artifact and log retention short.

## Additional controls for this shared repository

Protect this repository first. Require maintainer review of every change, including dependency updates. Exclude it from unattended merges. Do not create a tag called main. Restrict writes to trusted maintainers. Keep consumer secrets and private fixtures out of this repository.

The interface tests check existing input types, defaults, required flags and outputs against tests/interfaces.json. Add new optional inputs before updating consumers. Migrate callers first for incompatible changes. Review any baseline change separately. Test high-impact changes in a non-production consumer with a temporary reviewed commit before merging.

If a change breaks consumers, pause publishing and revert it by pull request. Start fresh runs after the revert and check the executed revisions in the logs. If compromise is suspected, disable affected deployments, investigate earlier runs, revoke affected credentials and restore known-good pins before resuming.
