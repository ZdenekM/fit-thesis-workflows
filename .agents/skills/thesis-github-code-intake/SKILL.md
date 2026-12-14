---
name: thesis-github-code-intake
description: Read-only GitHub repository and pull-request intake for BP/DP code evidence, including upstream PR contribution mode, frozen metadata/diff/comment/check snapshots, and handoff to code consistency and code quality review.
---

# Thesis GitHub Code Intake

Command routing: treat `scripts/<tool>` examples below as logical workflow
command names. On Windows, use the packaged
`dist\workflow-tools\bin\<tool>.cmd` or `.ps1` launcher from `README.md`; do
not run or click extensionless `scripts/<tool>` files.

Use this skill when a thesis round provides GitHub repository URLs, branch/tag
or commit references, pull request URLs, fork/upstream contribution context, or
when the student has no standalone repository and their code contribution lives
in one or more upstream PRs.

This skill is intake evidence, not a final code-quality judgment. It prepares
local evidence frozen at import time and a scoped code workspace for
`thesis-code-consistency` and `thesis-code-quality-review`. GitHub itself is a
live source; if the helper reads metadata, diffs, comments, checks, and checkout
state through separate commands, keep possible same-import drift as a caveat
unless a pinned SHA or submitted archive anchors the review.

A round whose code exists only in a live repository can declare that with
`scripts/review-round-start --profile <workflow-profile> --code-source github <case-id> [round-id]`, or `scripts/prepare-review-round --code-source github <case-id> [round-id]` on a round that already started. The
declaration makes this intake a required materiality next action, so the round
records that its code was expected rather than silently carrying no code
evidence. Resolve it by producing `outputs/github_code_intake.md` or by
accepting a typed limitation scoped to `github_intake`; until then the wave gate
and closeout block.

## Inputs

Use the active round unless the user specifies another:

```text
cases/<case-id>/case.md
cases/<case-id>/rounds/<round-id>/
  notes/
  inputs/
  work/
  outputs/
```

Typical user-provided inputs:

- GitHub PR URL: `https://github.com/<owner>/<repo>/pull/<number>`
- upstream repository and student GitHub login for PR discovery,
- standalone repository URL plus branch/tag/commit,
- expected thesis-relevant scope from the supervisor/student,
- submitted code archive or `CONTRIBUTIONS.md`/`README-THESIS.md`, if available.

## Process

1. Stay read-only. Do not comment on PRs, request reviews, push, merge, close,
   label, trigger workflows, or otherwise mutate GitHub state unless the user
   explicitly asks outside the thesis-review workflow.
2. If the task will feed sendable supervisor feedback, opponent materials, or final standalone evidence, use the required role agents and independent review according to the main repo workflow; no separate agent-use confirmation is needed.
3. Resolve the case and round. For supervisor feedback, run
   `scripts/check-supervisor-ready <case-id> [round-id]`; for opponent work, run
   `scripts/check-round-ready <case-id> [round-id]`.
4. If both a submitted code archive and GitHub source are available, treat the
   submitted archive as authoritative unless case/round notes explicitly declare
   GitHub as the submission source. If the two sources were not compared, record
   that limitation before making code-review findings.
5. Prefer structured GitHub MCP/App reads when available in the current agent
   session. Use `gh` CLI as the deterministic export mechanism and `git` only
   for local checkout/fetch inside the ignored round workspace.
6. For PR-based work, import each known PR URL:

   ```bash
   scripts/import-github-code <case-id> [round-id] \
     --pr-url https://github.com/<owner>/<repo>/pull/<number> \
     --student-login <login> \
     --expected-scope "<short scope>"
   ```

7. If only the upstream repo and student login are known, first discover PRs:

   ```bash
   scripts/import-github-code <case-id> [round-id] \
     --discover-prs <owner>/<repo> \
     --author <login>
   ```

8. For standalone GitHub repositories, import the repository metadata and
   checkout:

   ```bash
   scripts/import-github-code <case-id> [round-id] \
     --repo https://github.com/<owner>/<repo> \
     --commit <sha>
   ```

   Prefer a pinned commit SHA whenever the review must name the exact commit
   read (supervisor feedback, final/opponent review). `--ref <branch-or-tag>`
   instead imports a live ref and records that reproducibility limitation; keep
   it visible.

   When the student's work spans several repositories (for example code in one
   and stored test configurations in another), import them in one run and pin
   each to its own revision with `OWNER/REPO@REV` (the URL forms take `@REV`
   too):

   ```bash
   scripts/import-github-code <case-id> [round-id] \
     --repo <owner>/<code-repo>@<sha> \
     --repo <owner>/<tests-repo>@<sha>
   ```

   A hexadecimal `REV` of 7-64 characters is a commit: the checkout is kept
   only if its `HEAD` matches it, so a tag or branch spelled like the SHA is
   recorded as a limitation, not as the pinned commit (a tag or branch with a
   hexadecimal name needs the single-repository `--ref`). Any other `REV` is a
   branch or tag, with the live-ref limitation; it must name an exact fetched
   branch or tag (a name neither carries, or a branch and a tag at different
   commits, is a limitation, not a checkout). The first `@` after the
   repository name starts the revision, so a tag such as `pkg@1.2.3` works in
   both forms. The generated
   `inputs/github/code-manifest.generated.yml` names each repository's
   `requested_commit` or `requested_ref`, and its `checkout_sha` only when the
   checkout holds that revision. `--ref` and `--commit` are the
   single-repository shorthand; with several `--repo` values the helper refuses
   them, because one revision cannot be right for every repository. A second
   run for another repository would collide with the first intake, so name all
   of the round's repositories in one run.

   A private repository needs only `gh auth login` with an account that can
   read it: when `gh auth status --hostname github.com` succeeds, the import
   gives its `git` clones and fetches gh's credentials for that run instead of
   the operator's own git credentials, without changing the git configuration. Without confirmed gh access a private clone fails and is
   recorded as a limitation; it never waits for a password prompt.
9. Treat `outputs/github_code_intake.md` as the frozen operator evidence. It
   records imported URLs, PR/repo metadata, evidence files, checkout workspace,
   changed-file scope, and limitations.
10. For PR contribution mode, evaluate only student-owned contribution evidence:
   PR diffs, changed files, commits, tests/docs added by the PR, review
   discussion, CI state, and declared scope. Upstream code is context and
   baseline, not automatically the student's implementation.
11. Feed the scoped evidence to:
   - `thesis-code-consistency` for thesis text versus GitHub/code evidence,
   - `thesis-code-quality-review` for implementation/design risks in the
     student-owned contribution.
12. Do not run untrusted code, install dependencies, execute postinstall hooks,
   run Docker Compose, or use host secrets from the student checkout by default.
   Static inspection, git metadata, diffs, README/config/test inventory, and CI
   metadata are safe default actions.

## Model And Reasoning

Use the strongest available model with high reasoning effort when this intake
will feed supervisor feedback, opponent materials, code consistency, code
quality, or final standalone evidence. Use the strongest available tier of whichever provider runs this role, at `xhigh` effort; see `docs/agent-scheduling.md`. Packet prompts
generated for this skill must carry the same requirement. Do not downshift to
a low-cost model (a smaller Codex model or a small Claude tier) for the first or only pass over PR scope,
student contribution boundaries, GitHub-vs-archive authority, review/CI
limitations, or synthesis implications. Mechanical helper summaries may use
cheaper models only when validator-backed and consumed by a high-reasoning
semantic pass.

## Output

The helper writes ignored case-local evidence:

```text
inputs/github/
  code-manifest.generated.yml
  repos/<owner>__<repo>/
  prs/<owner>__<repo>__pr-<number>/
work/github-intake/
  changed-files.tsv
  contribution-map.md
  *.inventory.md
work/code/
  <owner>__<repo>__pr-<number>/
  <owner>__<repo>__standalone/
outputs/github_code_intake.md
```

`outputs/github_code_intake.md` is internal/operator evidence. Student-facing
feedback should include only selected, phase-appropriate action items such as:
"The thesis should clearly separate existing upstream functionality from the
changes introduced in PR #N" or "The PR has unresolved review/CI evidence that
needs to be addressed or explained before final submission."

Do not paste raw PR comment bodies, reviewer usernames, private PR URLs, branch
names, CI links, review-thread details, manifest hashes, local workspace paths,
or generated-draft state into student-facing or opponent-facing prose. Keep
those details in internal evidence; summarize review discussion as issue
patterns and cite the internal evidence privately.

## Review Loop

Standalone use of `outputs/github_code_intake.md` as final evidence requires an independent reviewer agent.
A downstream synthesis review certifies only the findings it uses, not the whole
standalone artifact.

`scripts/import-github-code` records itself as the generator in
`work/review_artifacts/github_code_intake.json`. The parent runs
`scripts/init-review-manifest <case-id> [round-id]` to record the generator. Each
rebuild replays the sidecar. When synthesis uses the intake, the parent runs `scripts/register-review-artifact <case-id> <round-id> outputs/github_code_intake.md --agent import-github-code --provider deterministic-helper --feeds <synthesis output> --used-findings <findings used>`, naming the script as the generator (as its sidecar does), never `parent-session`, because `generated_by` only grows. Run
`scripts/init-review-manifest --run-checks <case-id> [round-id]` and
`scripts/check-review-manifest --require-complete <case-id> [round-id]` before
relying on the review record.

## Agent Final Response Contract

When acting as a workflow agent, write full intake evidence to the owned round
files and keep the chat final response compact. Do not paste full Markdown
artifacts that are already on disk.

Use the default handoff shape in `docs/agent-scheduling.md#subagent-handoffs`,
plus any role-specific validation status, owned output paths, and limitations
that affect parent verification.

## Limits Of V1

- The helper is `gh`/`git` based; MCP/App reads are a workflow preference for
  agents, not a deterministic script dependency.
- V1 writes `outputs/github_code_intake.md`; a separate
  `outputs/pr_contribution_review.md` remains deferred.
- Multiple PR relation graphs, precise resolved/unresolved review-thread state,
  archive-vs-GitHub diffing, and automatic large-PR slicing are TODO items.
