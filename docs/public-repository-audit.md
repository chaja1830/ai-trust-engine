# Public repository audit

This read-only audit was run before the P1 changes. The remote reported public
visibility, main at `a80a2b52c5801a28782800db4cb20d7535cff57c`, and the open
improvement PR at `5f94b95bc285d77211c1124ae56dadcdec72c1df`.

## History and CI

- A full, non-shallow Git mirror contained 58 commits reachable from four
  advertised refs, including main, the improvement branch, and both PR refs.
  Gitleaks 8.24.3 `git --log-opts='--all --full-history' --redact=100` returned
  exit code 0 and zero findings.
- A supplemental scan of 126 distinct source, text and JSON blobs found no email,
  Korean mobile number, or resident-ID patterns. Repository filenames showed no
  tracked database, model-weight, or conventional credential files. Git commit
  author and committer metadata contains contact fields. Their values are omitted
  here. The reviewed fixtures are identified as synthetic. Pattern checks cannot
  establish whether arbitrary prose contains real user data.
- Seven available Actions job logs were scanned for common provider tokens,
  private keys, credential assignments and the same contact patterns. Zero
  matches. Run IDs were 47176475142, 47184018275, 47186683891, 47188786997,
  47190725130, 47262824037 and 47263374817. The scan does not cover deleted,
  inaccessible, or unadvertised history or provider-secret values.
- No credential rotation, history rewrite, visibility change, or main merge was
  performed.

## Reuse terms

The project root has no license file in either audited branch. The vendored MIT
skill has its own notice. Public visibility alone does not grant an open-source
license for the project's code. Choosing a project license is pending.

Pinned direct dependencies are Mem0, LangGraph and its SQLite checkpointer,
ollama-python, and qdrant-client. Official upstream terms and weight sources are
listed in [the upstream inventory](upstreams.md). Mem0 and qdrant-client use
Apache-2.0. LangGraph and the Ollama Python client use MIT. Model terms apply
separately: Bespoke-MiniCheck uses CC BY-NC 4.0, Qwen2.5-3B uses the Qwen Research
License, Llama 3.2 uses its Community License, and Nomic Embed Text is listed
under Apache-2.0. Model weights are fetched at runtime. Individual transitive
dependency review and a project license decision remain open.

[Gitleaks](https://github.com/gitleaks/gitleaks) · [Bespoke model terms](https://huggingface.co/bespokelabs/Bespoke-MiniCheck-7B#license)

The installed pinned package metadata also reports Apache-2.0 for mem0ai
2.2.1 and qdrant-client 1.20.0, and MIT for langgraph 1.2.25,
langgraph-checkpoint-sqlite 3.1.3, and ollama 0.6.4.

## Follow-up using the existing audit tools

The follow-up reused Gitleaks 8.24.3 on the local history at
`ac7fbcc88526f038a1bd983963a697f6bdc79229`. Gitleaks reported 62 scanned commits
and zero findings. The staged six-file status-and-research change that was
published as `74e2b0b54f2d1266f2d0f2ed7267b80f5f05161f` also returned zero
findings. These checks supplement the four-ref baseline audit above. Actions
logs and non-secret personal-data checks were not repeated in this follow-up.

The existing environment used for the P1 live evaluation returned 58 installed
distributions via `python -m pip inspect --local`. All 58 had some license
metadata or classifier, and 40 declared a `License-Expression`. This is an
inventory of that environment, including tooling. The remaining 18 need
license-file lookup, and any distribution assessment still requires checking
the actual upstream terms and what is shipped. The project's code license
decision and the dependency terms review remain open.

## P0 current branch review

- Scope: remote improvement branch `1ace96a17f6b0871197563e51b60024d7d5187b6`, main `a80a2b52c5801a28782800db4cb20d7535cff57c`. The earlier full-ref scan is preserved above. The local mirror through `ac7fbcc` and staged document changes were rescanned with Gitleaks 8.24.3 with zero findings. Contact-pattern checks across the 20 changed files since the initial audit also returned zero hits. The local snapshot does not certify inaccessible or deleted history.
- Actions: queried the 9 improvement commits since the first audit and current main for the workflow's `workflow_dispatch` event. None returned a run. Re-fetched the seven known latest-attempt job logs and checked them for provider token, private-key, email, Korean mobile, and resident-ID patterns. No hits with the checked patterns. No workflow was dispatched for the audit, and historical attempts outside these logs remain outside its scope.
- Evidence: the smoke trace input hash matched the tracked synthetic example. The 16 answer IDs and six handover IDs came from the tracked synthetic evaluation sets. These provenance and pattern checks cover the published evidence files in the change set. They do not prove the absence of every type of personal data.
- Installed dependencies: [58-row license inventory](evidence/p0-license-inventory.md). The 40 modern metadata entries include installed license or notice files. Seventeen legacy entries were checked against their installed license texts. For `sqlite-vec==0.1.9`, the [exact PyPI release](https://pypi.org/project/sqlite-vec/0.1.9/) and [upstream packaging license](https://github.com/asg017/sqlite-vec/blob/main/sqlite-dist.toml) agree on the MIT and Apache-2.0 options. The wheel has no separate license file. Reassess obligations before bundling wheels or binaries.
- Models: use the existing local stack for non-commercial research and evaluation. The [Bespoke model card](https://huggingface.co/bespokelabs/Bespoke-MiniCheck-7B#license) specifies CC BY-NC 4.0. The [Qwen Research License](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE) defines its non-commercial grant for research or evaluation. The [Llama Community License](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct/blob/main/LICENSE.txt) and [Nomic model terms](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5) apply separately. The repository does not bundle the weights.
- Owner decision remains: the project's documented non-commercial operating scope is confirmed. A project-wide source license is still absent. Whether to grant third-party source reuse and on what terms requires a project-owner decision. A license that restricts commercial fields of use falls outside the OSI Open Source Definition. [GitHub licensing guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository) · [Open Source Definition](https://opensource.org/osd)
