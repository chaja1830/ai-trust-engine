# AI TRUST ENGINE

Before working on this repository, read [PROJECT_STATUS.md](PROJECT_STATUS.md) for current scope, verified results, outstanding work, and approval requirements.

## Verification rules for development

- Check the user's constraints and the current branch before changing code. Confirm product and integration claims against their official sources. If account access or runtime behavior has not been tested, say so.
- Evaluate claims independently. Explain material evidence against a claim and update the conclusion when new evidence changes it.
- Reproduce a reported defect with a failing test through the relevant public interface. Make the smallest fix, rerun the test, and record the exact results.
- For a review, check both behavior against the user's requirements and the implementation against repository conventions. Verify a suspected defect before changing the code.
- Distinguish installed, loaded, and executed. Report whether an observed result came from a mock, a live command, or an end-to-end run. Include the relevant command, log, or commit for completion claims.
- If a step is blocked, state the blocker and what remains. Never report another agent's review, approval, deployment, or handoff as finished without its result.

Workflow references: [Matt Pocock's pinned skill set](https://github.com/mattpocock/skills/tree/e4d08bbd9e963d9c2ffabefe892a6b2e7f3d1ed1) and the [vendored anti-sycophancy procedure](vendor/anti-sycophancy/SKILL.md).
