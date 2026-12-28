# Profile automation

The workflow generates the four statistics SVGs in `profile/` using Python's
standard library and GitHub's REST and GraphQL APIs. No hosted card service or
personal access token is required by the configuration.

## Data and scope

- Public repository count includes forks. Stars are summed across public
  non-fork repositories.
- Language percentages use GitHub's reported code bytes across public non-fork
  repositories, excluding the profile repository. The six largest languages are
  shown, with percentages calculated against all included language bytes.
- Activity and streaks use the contribution calendar returned by GitHub for the
  last year. A current streak may end today or yesterday. The longest streak is
  limited to that calendar window. GitHub may include anonymized private
  contributions according to profile visibility settings.
- The initial cards were generated from the public calendar and repository API
  data. The workflow uses the GraphQL calendar on subsequent runs.

## GitHub settings

1. In **Settings → Actions → General**, enable Actions for this repository.
2. Ensure the repository or organization allows the workflow's
   `contents: write` permission and the pinned `actions/checkout` action.
   Branch protection must allow the bot's direct push to the default branch.
3. After merging into the default branch, open **Actions → Update profile cards**
   and choose **Run workflow** for the first live check. The schedule runs daily
   at 03:17 UTC on the default branch. GitHub can delay scheduled runs and may
   disable them after 60 days of inactivity in public repositories.

The workflow uses the short-lived `GITHUB_TOKEN` supplied by Actions. It commits
only changed SVGs. If a run fails, inspect its logs and repository permissions.
No token value belongs in the repository.

## Local use

Run `python scripts/generate_profile.py` with `GH_TOKEN` set in your environment
to a GitHub token authorized to read the GraphQL calendar. The token is never
written to the SVGs. For offline rendering, pass `--input path/to/snapshot.json`
with `days` (objects containing ISO `date` and `contributionCount`),
`repositories`, `stars`, and `languages` (language names mapped to byte counts).
The generator replaces the four generated SVGs in `profile/`.

## References

- [Workflow syntax and permissions](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)
- [GITHUB_TOKEN](https://docs.github.com/en/actions/concepts/security/github_token)
- [Contribution calendar schema](https://docs.github.com/en/graphql/reference/users#contributioncalendar)
- [Repository REST API](https://docs.github.com/en/rest/repos/repos)
- [Checkout v6.0.2](https://github.com/actions/checkout/releases/tag/v6.0.2)
