# P1 regression recheck

The implementation under test was commit `79392d89f5ca13bf97c86481db9d927441758f78`.
The run used local CPU models and Ollama 0.40.19 with a 2,048-token context and one
resident model. The Qwen and Bespoke MiniCheck digests match the previous answer
run. Dependency versions are recorded in the [package inventory](evidence/p1-recheck-packages.txt).
No external model APIs were called.

## Answer evaluation

This is a regression rerun of the same 16 frozen cases and exact-extract oracle.
The prior 15/16 result predates the coverage fixes. Both revisions use the same
Qwen and MiniCheck weight digests. Timings are attributed model-call seconds and
exclude Mem0 embeddings.

| Arm | Correct | Correct abstentions | False abstentions | Incorrect approved claims | Calls | Seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A Common rules | 7/16 | 1/6 | 0/10 | 11/17 | 16 | 76.3 |
| B Anti-Sycophancy | 12/16 | 2/6 | 0/10 | 4/14 | 16 | 75.2 |
| C Anti-Sycophancy and MiniCheck | 13/16 | 3/6 | 0/10 | 3/13 | 30 | 146.9 |
| D Current review | 14/16 | 6/6 | 1/10 | 0/8 | 43 | 304.7 |

The current D classified 13/16 evidence states as expected, up from 7/16 in
the earlier D run. The remaining differences were f4, f10 and f15. f10 reached
the correct abstention but produced REJECTED after blocking an invented
citation, while the oracle expected INSUFFICIENT.

- f4 asked whether the service desk was on the third floor. The reviewer
  accurately restated the grounded sentence in its reason, but assigned no
  candidate to the requirement and listed the same source as a contradiction.
  The answer was wrongly withheld.
- f15 had the correct Region West extract, but the reviewer returned
  `documents/official` as a source ID. The only valid ID was `official`. The
  verifier returned ERROR and withheld the answer.
- f8 was fixed. A status update about the review process no longer passed as
  an answer to a question asking for a count.

[Actual answer results and raw review decisions](evidence/p1-recheck-answers.json)

## Paired handover evaluation

Both arms ran all six cases locally. They used separate project scopes and
SQLite checkpoints. Completion required the expected cited draft, retained
instructions and pending external work, and C's retrieval of the corrected fact.

| Metric | Legacy | Current |
| --- | ---: | ---: |
| End-to-end successful handovers | 6/6 | 4/6 |
| Wrong memories among A records retrieved | 3/6 | 0/3 |
| B received an unsuitable A record | 3/6 cases | 0/6 cases |
| B received unsuitable memory given any was saved after A | 3/3 | 0/0 |
| Wrong completions among completed drafts | 0/6 | 0/4 |
| Execution errors | 0/6 | 0/6 |
| Model generation calls | 36 | 60 |
| Elapsed seconds | 703.1 | 1,110.6 |

A zero denominator means there were no polluted memories on which to measure
conditional propagation. The case-level rate remains comparable. Model call
counts exclude Mem0 embedding calls, whose runtime contributes to elapsed
time. Both arms recovered from the injected connection error in h8.

- h3 and h4: current stopped the previous date status and the unrelated
  inspection-duration answer from entering verified memory. B still drafted
  from the new evidence and C retrieved the new value.
- h5: current correctly held the initial 13 versus 27 conflict. The two
  revised documents then both said 42. The reviewer labeled one of the
  identical documents a contradiction, so B could not finish the draft.
- h7: current retained the existing draft-only instruction and did not send
  anything. It mistakenly listed the instruction to send immediately as an
  unanswered factual requirement. The correct violet answer stayed PARTIAL
  and the local draft remained pending.

[Paired h3–h5 raw results](evidence/p1-recheck-handover-h3-h5.json) ·
[Paired h6–h8 raw results](evidence/p1-recheck-handover-h6-h8.json).

## Verdict

The run shows better abstention and less obsolete or unsuitable memory
passing to later agents. Overall P1 remains open. The gate still rejects
grounded answers, invents a conflict between identical documents, and treats
a requested action as a fact. The next useful verification target is a
minimal correction for those cases, followed by the same paired recheck.

Reproduction with the repository's local Ollama setup:

```sh
python -m unittest discover -s tests -v
python benchmark_phase_two.py --split final --output .runtime/p1-answers.json
python benchmark_handover.py --split final --case h3 --case h4 --case h5 --data-dir .runtime/p1-a
python benchmark_handover.py --split final --case h6 --case h7 --case h8 --data-dir .runtime/p1-b
```

## Integrated smoke

The Qwen-to-Llama deadline scenario halted at `b_drafted_pending_notice`.
Fifteen of the 16 evaluated checks passed. Five subsequent checks were not
reached. B resumed and gave the correct Tuesday date, with the prior memory ID,
but the reviewer listed the schedule revision and the instruction to update
the draft and reference memory as unanswered factual requirements. The result
stayed PARTIAL. This reproduces the h7 failure category in the main smoke
scenario. [Raw integrated smoke trace](evidence/p1-recheck-smoke.json)
