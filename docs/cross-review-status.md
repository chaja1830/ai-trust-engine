# Cross-review follow-up

Review basis was `5f94b95bc285d77211c1124ae56dadcdec72c1df`. Gemini and Claude
observations below are attributed to the user-provided summaries. Neither is
independent execution evidence. Implementation decisions follow the source and
tests. The proposed sequence is the user's supplied ChatGPT sequence.

| ID | Source observation or proposal | Disposition |
| --- | --- | --- |
| C0 | Public history, CI exposure and licenses | Read-only audit performed. Project license choice and transitive review remain open. |
| G1, C2 | f4 grounded confirmation was withheld | Rephrase simple English confirmation tags for factual review. Existing relevance and grounding checks remain required. |
| G2, C1 | f15 returned a path-shaped document reference | Accept a path alias only when its suffix names a known active source. Retry another unknown source once. Continued invalid output remains ERROR. Filtering out unknown references and approving unchecked claims is rejected. Counterevidence enums are deferred pending model-compatibility verification. |
| G3, C7 | PARTIAL memory and bundled controls | Existing isolation retained. Individual admission and ablations are P2 work. |
| G4, C8 | Memory search and replacement scope | Source/hash checks and prior-question retrieval verified in the source. Multi-fact correction and separate facts need dedicated P2 tests before changing replacement. |
| G5, C4 | English rules and review expense | Rules remain limited to covered patterns. Korean and other language tests are P3. Call counts and timing remain in evaluation outputs. |
| C3 | Input/output limit handling | Explicit context length, request truncation disabled, output termination checked, and generation metadata recorded in synthetic traces. Confirm behavior with a real local context probe. |
| C5 | ERROR could appear as missing evidence | A technical verification failure now reaches handover history as `verification_error`. |
| C6 | Invented memory IDs can interrupt handoff | Enhanced pipeline records a verification error, leaves tasks open, and withholds draft and memory writes. Schema enums and silently dropping IDs were excluded. The legacy comparison remains available. |
| C9 | Hashes, infer=False, MiniCheck response rules and splitting | Existing behavior, pending targeted evidence of a defect. A plain hash is not an authentication mechanism. |
| C10 | Replay caching and cost optimization | Deferred to P4. Current measurements come from live calls. |
| C11 | Limits of the original benchmark | Existing fixtures are a regression suite. Independent data and ablations are still required for wider claims. |
| C12 | Benchmark and temporal-memory candidates | Research candidates supplied by Claude. Availability, terms, and fitness must be checked before adoption. |

The published audit has no credential values. The code is public and the
repository's own license is still unspecified. Findings and license limitations
are in the [public security review](public-repository-audit.md).

## Evidence for a new external review

Read `trust_engine/evidence.py`, `trust_engine/integration.py`, and
`trust_engine/memory.py` at the reported revision along with the raw evidence
linked in the final execution section. Preserve older evidence when comparing
results. Gemini and Claude API regression is a separate P5 task and requires
appropriate authorization.

## Live answer results

The unchanged 16-case answer suite ran locally. The A–D correct totals were
7/16, 12/16, 13/16, and 16/16 respectively. D improved from 14/16 on the
previous full recheck, with all six required abstentions and zero incorrect
approved claims among ten accepted pairs. f4 and f15 also passed a separate
focused real-model run. Exact evidence states matched 15/16. In f10 the
oracle expected INSUFFICIENT, while the system recorded REJECTED for an
invented citation and returned the correct abstention.

D used 43 attributed model calls and 267.4 seconds. C used 30 calls and
131.4 seconds. The earlier full D run also used 43 calls. Local timing
differences do not establish a speed improvement.

The real Ollama probe used a 512-token context. A short request stopped
normally, the long request was rejected with HTTP 400 at the input limit,
and an artificially capped one-token completion reported `length` and was
rejected. The test verifies these observed server signals. A token count
near the context limit would not by itself prove truncation.

[Full answer results](evidence/cross-review-answer-full.json) ·
[Targeted f4 and f15](evidence/cross-review-f4-f15.json) ·
[Context probe](evidence/cross-review-context.json) ·
[Installed dependency versions](evidence/cross-review-packages.txt)

The local Qwen-to-Llama integration smoke passed 21/21, including resumed
checkpoint, cited draft, stable memory ID under revision, and a pending
external submission. Unit tests passed 41/41. The invented-memory-ID case
and invalid counterevidence retry are covered by deterministic unit regressions.
The live evaluation has not deliberately induced a malformed memory ID.
[Integrated trace](evidence/cross-review-smoke.json)

## Reproduce with the pinned local runtime

Use the environment setup in [README](../README.md). Run on local Ollama
0.40.19 with a context of 2,048 tokens and one loaded model. The inherited
fixtures are hand-authored synthetic data, and no listed external dataset was
incorporated. The repository has no project-wide reuse license at this revision.

```sh
python -m unittest discover -s tests -v
python benchmark_phase_two.py --split final --output .runtime/review-answers.json
python run_integration.py --trace .runtime/review-smoke.json
python benchmark_handover.py --split final --case h3 --case h4 --case h5 --arm improved --data-dir .runtime/review-a
python benchmark_handover.py --split final --case h6 --case h7 --case h8 --arm improved --data-dir .runtime/review-b
```

## P1 completion for the existing regression set

The reviewed P1 code is commit `0145b7e6c67bd9b7fdc9064c1745912f7072445a`.
All six improved-arm local handover scenarios completed, with zero unsuitable
memory transfers, zero false task completions, and successful simulated
interruption recovery. The earlier paired legacy arm remains the comparison
for the workflow because this run retested the improved arm. Together with
the 16/16 answers, 21/21 smoke checks and 41/41 unit tests, this closes the
P1 regression work on the current fixtures. It does not establish wider
performance, independent holdout success, or external model integration.
[Handover h3–h5](evidence/cross-review-handover-h3-h5.json) ·
[Handover h6–h8](evidence/cross-review-handover-h6-h8.json)

The review handoff consists of this file, the unchanged test fixtures, the
linked raw evidence, and the exact implementation snapshot in
[trust_engine](https://github.com/chaja1830/ai-trust-engine/tree/0145b7e6c67bd9b7fdc9064c1745912f7072445a/trust_engine).
