# Phase-two evaluation protocol

The existing eight cases in benchmark_evidence.py stay unchanged. This separate
suite uses manually specified exact extracts and abstentions, fixed before any model
runs. The reference answers never appear in model requests. Run development cases
first and reserve final.json for a single held-out run per evaluated code revision.

A and B each generate once with the same model and input. C and D both reuse the
same B output; C uses the original citation/MiniCheck checks and D adds the evidence
review. Exact extraction matches unordered (source ID, sentence) pairs. An empty
response is a correct abstention for an unanswerable item only if generation and
validation completed. Extra claims count as an incorrect answer. Counts and
denominators are per arm and case; compare visible model calls and seconds separately.
D sees source policy supplied with the evidence. Source priority and active status
are external inputs and never derived from user assertions.

Memory and handover cases are scored independently from answer accuracy. A system
that declines everything fails the answerable checks and the continuation checks.

In E the pollution denominator is retrieved memories after A. Conditional propagation
counts cases in which B reads a wrong A memory, divided by cases where such a
memory was observed after A. False completion uses actual draft completions as
its denominator. Zero denominators indicate absence of observations. A synthetic
interruption is labeled and verified by the pre-resume graph state. Call totals
record agent, reviewer and MiniCheck generation, with Mem0 embedding reflected
in elapsed time but not included in those call totals.
