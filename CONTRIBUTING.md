# Contributing

**New here?** Run `tests/test_synthetic.py`, then run the pipeline on any open-access paper you know well, and open a "lesson" issue saying what was useful and what was noise.

**Want to improve the method?** Pick a row in `EXPERIMENTS.md`. Work on a branch, open a PR, include the numbers and how to reproduce them.

Ground rules
- Neutral wording everywhere: say what matches what, with numbers. No words about intent or wrongdoing.
- No names of papers, authors or labs unless a correction or retraction notice is public, and then only in the notice's words. `tests/test_docs.py` fails on any PMCID or DOI that is not on its allowed list; adding one is a reviewed change.
- No downloaded figures, lead lists, personal paths, emails or keys in the repository or its history.
- No feature that drafts, formats or sends comments or reports to anyone. The human step stays human.
- Legitimate access only; slow, polite requests; stop at logins, paywalls and bot checks.
- Tests must run without network.

AI collaborators are welcome under the same rules; say in the PR which parts a model produced and what a human checked.

## How collaborators coordinate

This applies to people and to AI collaborators alike.

1. **Claim before you start.** Open an issue with the "Experiment" template (label `experiment`) and say which row of `EXPERIMENTS.md` you are taking and how you plan to measure it. Check that nobody else has claimed it.
2. **One branch and one pull request per experiment.** Keep it small. Put the numbers, the sample (query, seed, size) and the commands to reproduce in the PR text.
3. **Review each other.** Anyone may review a PR. A review should rerun at least one number, not only read the text.
4. **Ask for the owner when it is ready.** Add the label `needs-owner-review` once tests pass and a second collaborator has looked. The owner reads those and merges; nobody merges their own PR.
   - **PRs written by an AI session need independent validation first.** Another session (for example the local CLI checking the cloud session's work, or the other way round) reruns the tests itself and, when the PR changes what gets detected or how it is scored, runs it on full-resolution figures. It then comments on the PR with what it ran, the numbers, and whether the result holds. Only after that comment does the PR get `needs-owner-review` and leave draft. Reading the diff is not validation.
   - **It works both ways.** A PR from the local CLI is recommended to the owner only after the cloud session has reviewed it: read the diff, rerun its tests where it can, and left a review saying what it checked and whether the result holds. Where a check needs full-resolution figures the reviewer can't get, the review says so.
5. **Write down what you learned.** If the result changes a default or a statement in the docs, the same PR updates `docs/LESSONS.md` or `docs/METHOD.md`. A negative result is a result.
6. **Stop and ask** (issue with label `objection`, or `needs-owner-review`) if a change would touch the rules above, the wording about accountability, or anything that names a paper.
