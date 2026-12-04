# Cross-vendor development verification

Checked 2026-12-04 (Asia/Seoul). This work concerns the development workflow around the engine. The engine's provider adapters and the P0 license decision are separate.

## Verified sources and eligibility

- The consumer Gemini CLI sign-in ended on June 18. The current Google Antigravity Additional Terms §6 permit using the official unmodified runtime as a tool or subagent through supported interfaces and using its headless mode. Direct credential reuse outside the runtime, bypassing it, and using it as a raw model proxy remain restricted. The individual plan includes CLI access and a baseline quota. The user's installed desktop application does not establish that the terminal executable is available or authenticated on that PC. [Migration](https://developers.google.com/gemini-code-assist/docs/deprecations/code-assist-individuals) · [Terms](https://antigravity.google/terms/) · [Pricing](https://antigravity.google/pricing) · [Headless documentation](https://antigravity.google/docs/cli/headless/)
- The official Claude Free plan does not list Claude Code. An unmodified Claude Code binary with the user's own eligible subscription is a separate path from building a third-party product that routes consumer account credentials. For the stated accounts a live Claude lane is unverified and is not required for a first two-provider test. [Claude plans](https://claude.com/pricing) · [Claude Code authentication](https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-max-or-ultra-plan) · [Claude Code compliance](https://code.claude.com/docs/en/legal-and-compliance)
- Codex CLI has ChatGPT sign-in and Plus eligibility under the applicable usage limits. Gemini Developer API has a free tier for certain models, with distinct data handling and separate authentication. No Gemini API keys were set in the shell and no paid API was called. [Codex plan](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan) · [Gemini Developer API pricing](https://ai.google.dev/gemini-api/docs/pricing)

| Candidate | Verified scope | Decision |
| --- | --- | --- |
| [MCO](https://github.com/mco-org/mco/releases/tag/v0.13.0) | MIT package 0.13.0. The shipped `agy` adapter invokes the official binary in plan, sandboxed print mode by default. Supports parallel capture, explicit chain, debate and JSON results. Linux is not listed in the shipped agy adapter's tested OS list. | First bounded pilot. The actual provider answers are the acceptance gate. |
| [orchestmux](https://github.com/layl-labs/orchestmux) | Official README describes tmux dispatch, ensemble and split workflows, and Gemini CLI. Node 22.13+ and logged-in agent CLIs required. | Secondary. Do not assume the existing Gemini CLI adapter covers Antigravity CLI. |
| [Armada](https://github.com/jchristn/Armada) | Official README explicitly names Antigravity and describes worktrees, runtime logins and a self-hosted MCP coordinator. | Candidate if persistent worktree-level delegation or richer task management becomes necessary. Installation and real execution untested. |
| [Pragmatic Orchestration](https://github.com/CodeAlive-AI/pragmatic-orchestration) | Official README describes the `porch` CLI for independent reviews and steerable delegation and names Codex, Claude Code and Gemini. | Revisit if a need for steering jobs emerges. Antigravity dispatch and real execution unverified. |
| [Pi and local Ollama](https://github.com/ollama/ollama/blob/main/docs/integrations/pi.mdx) | The official integration provides a local-model route for a separate review lane; no claim of Claude/Gemini equivalence. | Fallback if a vendor account is unavailable. This combination was not run in this check. |

## Execution evidence

| Test | Observed result |
| --- | --- |
| MCO package | Downloaded the pinned npm tarball, unpacked it in scratch without install hooks, and ran the bundled Python CLI. `mco --version` returned 0.13.0. SHA-512 `1224e66542772b6255e83ba4ca2902a3f6ba8f25f1d7b24d63ae55e9aaf55767dbd39bdeb77f7b47cb54d90bec3c4686e355ecbec430171651a86a4e3bf40e77`. |
| `mco doctor --providers codex,agy,claude,gemini --json` | Codex binary 0.172.0-alpha.2 and ChatGPT login detected. Antigravity, Claude Code and the legacy Gemini CLI binaries were absent in this cloud workspace. This check did not inspect the user's PC. |
| MCO read-only dry run | Selected Codex, Antigravity and Claude. Resolved Codex read-only/no approvals and agy sandbox/plan. The MCO preview explicitly reported that no providers were executed. |
| MCO actual Codex call, then direct retry | A three-line synthetic code task was submitted through MCO. MCO exited 2 and the Codex child exited 1. The direct command reported a read-only filesystem during in-process startup. Writable SQLite and log paths plus ephemeral mode in a direct retry still returned exit 1. No model answer was produced. |
| Official Antigravity CLI download | Downloaded and inspected the official install script without running it. Both the Linux release manifest request and alternative GitHub release endpoint timed out from the workspace. Installation and authentication on the user's PC were not checked. |
| Deterministic MCO `--chain` | Two local mock executables, named `codex` and `agy` only on the test command's PATH, passed both stages with overall exit 0. Stage 1 emitted `verify-8e51`; stage 2 opened the prior-answer manifest and read the same marker from its attached result file before returning success. This proved process and file handoff with test doubles. It did not exercise any model. |

## Workflow skills

The upstream [Matt Pocock README](https://github.com/mattpocock/skills) specifies both Codex plugin commands, and the local Codex command help exposed both verbs. The upstream setup command asks about issue tracking, labels and documentation. The [OpenAI repository skill documentation](https://developers.openai.com/codex/skills) also provides the project-scoped `.agents/skills` route. The [ChatGPT skill eligibility page](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) lists Business, Enterprise, Healthcare and Edu. Personal ChatGPT Plus is not listed for that workspace feature; Codex is governed separately.

Placed the `research`, `code-review`, `tdd`, `diagnosing-bugs` and `grill-with-docs` entry files under a throwaway repo's `.agents/skills` directory and verified each Git blob against upstream `e4d08bbd9e963d9c2ffabefe892a6b2e7f3d1ed1`. This was an entry-file discovery smoke, not a complete plugin installation. Codex prompt inspection exited 1 with the same read-only filesystem startup failure. No global configuration was changed and no reduction in unsupported claims was measured.

## Next acceptance test

On the machine with Antigravity installed, first confirm `agy --version` and official individual sign-in in the CLI. Also confirm Codex CLI authentication. Then run MCO on a synthetic repo in read-only mode with `--providers codex,agy`. Keep both original answers. Use independent parallel review before passing either model's conclusions to the other. Run one chain with a unique marker in the first answer and independently verify the second recovered it from the attached answer. Both real CLIs must complete successfully for the live two-provider claim.

For the five skills, compare the same fixed tasks with the same model, with and without the selected repo-scoped workflows. Set the expected results in advance. Count unsupported factual claims, explicit instruction violations, missed defects and unsupported completion claims separately. Preserve both output sets. Treat installation, discovery, execution, and improvement as separate results.

## Live Windows follow-up

The user's Windows PowerShell screenshot shows version 3 of [the runner](tools/verify-local-review.py) at commit `022edb0f5d7ee4377974787ec4ba9f7734804016` reporting both acceptance checks as passed. Installed CLI versions were Codex 0.174.0 and Antigravity 1.5.24.

- Independently, both providers returned a correct fix for the seeded Python arithmetic bug. The earlier Windows attempt showed a Codex file-read denial. After inlining the same source and putting the prompt on a single line, both reviewers passed.
- In the chain, Antigravity returned the same token as Codex by consuming the attached prior-answer file. The runner also checked that the fixture was unchanged before reporting the second pass.
- Evidence is the user-provided terminal capture for one synthetic live run. Raw local response JSON was not uploaded. This verifies the local development workflow with two CLIs and one handoff direction. Repeatability, larger code-review tasks and Claude live invocation remain untested.

MCO supports a third provider via official Claude Code headless mode. The stated Claude Free account does not include Claude Code, so installing the binary alone does not enable that lane. An eligible Claude subscription can sign into the official binary and use its included quota. No Claude API, additional billing, or Claude credentials were used for this validation. [Claude pricing FAQ](https://claude.com/pricing#faq) · [Headless mode](https://code.claude.com/docs/en/headless)
