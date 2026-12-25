# Workflow: from spec to merge

## Rules
- Two parties write tests for every feature: model A (writes the code) and
  a blind tester (model B or a person).
- The blind tester never sees the code. They write tests from the spec only:
  inputs, expected outputs, examples, edge cases.
- What decides is that **all** tests pass in CI. We do not count tests and
  we do not check who wrote them.
- Only the owner merges, and only when the ruleset allows it.

## Where tests live
| Folder | Written by | Sees the code? |
|---|---|---|
| `tests/blind/` | Model B or a person | No, spec only |
| everything else (`test_*.py`) | Model A | Yes |

CI runs them in two steps, so the Checks page shows whose tests failed.
A failure names its file, for example
`FAILED tests/blind/test_gap.py::test_gap_before_empty_slot`.

## Steps
1. **You** write `docs/specs/<feature>.md`: function names, inputs, outputs,
   examples, edge cases.
2. **You** create `feature/<name>` and push it.
3. **Blind tester** writes tests in `tests/blind/` from the spec, and pushes
   to the branch. No PR yet, so CI does not run: there is no code to test.
4. **Model A** writes the code and its own tests. pre-commit runs Ruff on
   every commit.
5. **Open the PR.** CI (job `tests`) runs:
   Ruff lint, Ruff format check, model A's tests, blind tests.
6. **All green**, then the code review: model B or Copilot reviews clean code
   and scalability. Model A replies or fixes. At most 2 rounds, then you
   decide.
7. **Merge gate (ruleset `protect-main`)**: PR required, `tests` green,
   branch up to date, all conversations resolved, no force push or delete.
8. **You merge** with a merge commit and delete the branch.
9. **CI runs again on `main`** after the merge, to confirm main is green.
   Later, deployment (CD) will start from this run.

Planned, not built yet: coverage threshold (`--cov-fail-under=95`), weekly
mutation testing (`mutmut`), the code reviewer (model B or Copilot).

## Diagram
Full picture: who gives the models their information, every step, and how to
see which test failed.

![Spec to merge workflow](images/spec-to-merge.png)

Short version, which GitHub draws from the text below:

```mermaid
flowchart TD
    S["1. You: spec.md"] --> BR["2. You: feature branch"]
    BR --> BT["3. Blind tester: tests/blind/<br/>spec only, push, no PR"]
    BT --> A["4. Model A: code + own tests<br/>pre-commit runs Ruff"]
    A --> PR["5. Open PR"]
    PR --> CI{"CI job: tests<br/>Ruff lint and format<br/>model A's tests<br/>blind tests"}
    CI -- "any red" --> A
    CI -- "all green" --> RV["6. Review: model B or Copilot"]
    RV -- "comments" --> RP["Model A replies or fixes<br/>max 2 rounds"]
    RP --> RV
    RV -- "no open comments" --> G{"7. Merge gate<br/>ruleset protect-main"}
    G --> M["8. You merge"]
    M --> CM["9. CI runs on main"]
```
