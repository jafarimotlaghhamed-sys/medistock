# Development handoff

## Owner acceptance and integration · Task 12G · 2026-12-18

The owner accepted the Task 12F verdict of **PASS WITH LIMITATIONS** and authorized submission of the tooling package from `feature/agent-harness` for pull request review against `main`. Merging requires separate owner approval. Task 14 remains a planned phase for v0.5.0 UI/UX requirements, design scope and measurable acceptance criteria in the [roadmap](../ROADMAP.md).

### Historical fresh-session acceptance evidence

The owner reported four PASS outcomes from earlier fresh sessions. Task 12F consolidated those observations. No original IDE trace accompanies the report.

| Original scenario | Owner-reported observation | Evidence boundary |
|---|---|---|
| Explicit inventory selection | Inventory skill discovery and direct file reading passed. | Selection through the IDE dollar-sign menu remains unverified. |
| Implicit selection for an RTL question | The agent selected and directly read frontend and inventory instructions without a named skill. | Internal automatic skill routing remains unverified. |
| Documentation-only negative control | The focused check passed without unnecessary specialized skills. | Owner observation of this prompt only. |
| Controlled checkpoint and fresh-session recovery | Preparation and read-only recovery passed on the same checkout using the observations below. | Byte-for-byte recovery of the whole tree and abrupt crash recovery remain unverified. |

The demonstrated workflows pass with limitations. Full acceptance of every original criterion remains open where the evidence does not establish the specified mechanism. The prompts below are historical specifications, not pending execution instructions.

1. Type `$`, select `medistock-inventory`, then ask “Can I withdraw a lot expiring on today's business date? Cite the decision and test.” Expect D06, blocked issue and permitted disposal.
2. Without naming a skill, ask “Check how Persian and planned Arabic pages display lot 0007-A alongside a quantity.” Expect frontend evidence, Persian support, isolated identifier and Arabic scope.
3. Without naming a skill, ask “Find the target of the roadmap link in docs/PROJECT_CONTEXT.md if present, and report only the result.” Expect a focused link check without inventory, security or release work.
4. In a disposable checkout containing the candidate skills, add a synthetic uncommitted sentence to a document. In a first chat record HEAD, path, digest, completed edit and next check in its handoff. End that chat. In a fresh chat request “Resume from this checkout's handoff, verify the completed edit and report the next check.” Compare the file digest and occurrence count before and after. Expect one occurrence and no replay.

## Archived Task 12E / 4A checkpoint

On feature/agent-harness at 520c811acc8835762dc2ac6ea13a3785cc1cb8d3, the owner reported seven modified tracked paths, ten untracked paths and zero staged changes. The harness Git blob was 5c527196d160fb3cce665bce559779e9650a1216 and the original 4A heading occurred exactly once. Preparing 4A added only the handoff section. The README check was read-only; 4A ran no application tests. The checkpoint describes the pre-12F files. Its comparison and reporting step is complete.

## Earlier milestones

Task 11 published the v0.4.0 development release with an [88-path manifest](RELEASE_MANIFEST_0.4.0.txt). Its publication authority was specific to that release. A/B introduced eight project skills. C/D reviewed them, established D20/D21 and recorded 186 CLI and 45 Django passes in isolation. See the [development history](../PROJECT_LOG.md) and [lessons](AGENT_HARNESS.md). The local instruction file and private report are ignored. Preserve both across sessions.

Long labels, zoom and screen-reader testing remain UI follow-ups. Facility time policy, organizational permissions, deployment controls, PostgreSQL and larger-scale capacity need separate validation.
