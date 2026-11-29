# CapCut Integration Research Spike

Research date: 2026-11-29. User-reported editor version: Desktop 9.9.0.

## Official workflow

CapCut's [CapCut × Codex page](https://www.capcut.com/tools/capcut-x-codex) describes a connected workflow where users can provide an existing draft and supporting media, then request supported timeline refinements such as reordering or replacing clips and adjusting text, music, captions, and effects. This is evidence for that official connected workflow. The public page does not establish a Python API, direct access to local Desktop draft files, or compatibility with Desktop 9.9.0.

The linked [official installation skill](https://sf16-sg.tiktokcdn.com/obj/eden-sg/962370eh7nupenuhbo/capcut_codex_plugin/SKILL.md) describes installing a Codex plugin and using authentication/permissions. It was reviewed as documentation only; it was not installed or authorized. No CapCut-specific connector was available in the current environment. Cloud/service behavior and local project persistence still need direct validation for this project's requirements.

## Community candidates

- [pyCapCut](https://github.com/GuanYixuan/pyCapCut/blob/main/english_readme.md) generates/edits community-supported draft formats. Its compatibility evidence reaches versions up to 9.5.x in the reviewed table; Desktop 9.9.0 is not established. The project notes API evolution.
- [capcut_mcp](https://github.com/mynrd/capcut_mcp) manipulates project draft data and describes the format as undocumented/version-sensitive. Its documentation mentions testing on 8.3 and partial JSON/list behavior on 9.8; this does not validate 9.9.0.

These are research candidates only. Neither dependency was installed or executed. No external API or project schema is assumed.

## Local evidence and status

CapCut is installed in a `9.9.0.4252` application directory, consistent with the user's reported 9.9.0 version. The open CapCut UI showed `AI_EDITOR_TEST_001` with one timeline clip and displayed duration `00:01:38:23`, rather than the 15-second fixture originally described. The clip's source media remains in its original location. The user confirmed the project was disposable and authorized the test. All experimental writes were limited to the CapCut-generated `-copy` project while the app was closed; the original folder and media stayed unchanged. During TASK-002, the duplicate was restored, reopened at its original duration, and played. CapCut changed four metadata files on open; the post-open state was preserved as ignored evidence, and the duplicate was restored once more to exact baseline hashes after closing the app. CapCut is currently closed.

## Offline proof of concept

The user authorized testing this disposable project. CapCut's own Duplicate command created `AI_EDITOR_TEST_001-copy`; a file-level baseline of that CapCut-created copy was saved before experiments. With CapCut closed, a local Python proof script changed only the duplicate's root and nested timeline JSON plus its duration metadata. It removed source interval 5–8 seconds, split the original one-clip video track into two 1x segments, and closed the target timeline gap.

The CapCut-native duplicate opened on Desktop 9.9.0.4252 with duration `00:01:35:23` (95.766666 seconds). Both segments could be selected in the editor. Playback advanced across the join and reached the final frame at the displayed duration. The copy was saved using CapCut, closed normally, and reopened; the two segments and duration persisted. SHA-256 checks confirmed the original project and source media remained unchanged. The pre-edit CapCut-native duplicate backup also remained unchanged. No export render or objective audio-sync measurement was made.

This supports an `OFFLINE_ONLY` result for this narrow, simple draft and this experimental procedure: one 30 fps video track, one 1x clip with embedded audio, no effects/transitions/text, offline edit on a closed duplicate, then native app reopen/save/reopen validation. It does not establish production writing, support for other project features, or live editing. Audio synchronization was not objectively measured and no rendered export was checked. Direct writes to unknown formats and open projects remain prohibited.

## Next validation

TASK-002 now provides a read-only, versioned adapter and generic snapshot contract. Restoration from a verified pristine backup was completed on the disposable copy. Before any later write-capability task, expand disposable validation across additional features and establish explicit backups, closed-app safeguards, reopen/persistence checks, and compatibility rules. Never test by writing into the source project or an open project.
