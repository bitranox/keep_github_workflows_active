# Open work

Standing backlog. Edit line by line, never rewrite wholesale. When an item is finished, delete
its line; the reason it closed belongs in the commit message, CHANGELOG or git history.

- [ ] (2026-12-03) [10] USER: find out why the weekly Friday 03:47 UTC cron of
  `activate_workflows.yml` and `activate_workflows_priv.yml` never runs | size: unknown, a read-only
  investigation first | open: on 2026-12-03 neither workflow had a single `schedule` run in a run
  history reaching back to 2026-11-23 (both `active`), while the CI and CodeQL schedules of this repo
  did run. The bitranox job is unaffected in practice (its `if` is commented out, so it runs on every
  push here), but the RotekHandelsGmbH job runs ONLY on that cron, so the Rotek repos are probably never
  re-enabled | next: after 2026-12-04 03:47 UTC list
  `gh api 'repos/bitranox/keep_github_workflows_active/actions/workflows/activate_workflows_priv.yml/runs?event=schedule'`;
  if still empty, compare these two workflows with the CI workflow whose schedule does fire
