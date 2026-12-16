# Development release handoff

The owner authorized publication of the D1–D7 development release through a pull request to main. The [release manifest](RELEASE_MANIFEST_0.4.0.txt) lists all 88 public files. The release checkpoint is the v0.4.0 tag on the verified main commit and its published GitHub release. When resuming publication, check the remote branch, PR, tag and release before retrying.

To reproduce, start with the [local setup](WEB_SETUP.md), migrate a fresh database and run both suites, the [restoration rehearsal](MIGRATION.md) and `python -m benchmarks.inventory`. See the [release notes](RELEASE_NOTES_0.4.0.md) for measurements and outstanding work. Keep operational data and account material private. Changes since the candidate require revalidation.

After each meaningful completed development package, append an English entry to [PROJECT_LOG.md](../PROJECT_LOG.md) covering the change, its rationale, verification and outstanding limits. Preserve earlier entries.

Follow-up UI work includes long labels, zoom and screen-reader testing. Facility time policy, organizational permissions, deployment controls, PostgreSQL and larger-scale capacity need separate validation.
