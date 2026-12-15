# Release handoff

The v0.3.0 candidate passed 186 tests. Local educational cutover and recovery rehearsal completed on 2026-12-15. Reopening the operational file and reading catalog, summary, history and alert reports preserved its digest. Backup locations and hashes belong in the private operator record.

Run `python -m pytest -q` and `git diff --check` from the repository root for repeatable checks. Include the new source modules, tests and English documentation in the release selection. Keep the data directory private except for its placeholder. The release awaits the owner's publication decision.

See the [migration guide](MIGRATION.md), [release notes](RELEASE_NOTES_0.3.0.md) and [roadmap](../ROADMAP.md).
