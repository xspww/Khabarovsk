# UI readability refactor plan

## User goal

Refactor the reviewed UI files so a reader can follow them. Remove minification. Split the work into branches. A poteto-agent confirms the target list before edits. No behavior change. The user reviews after returning.

## Definition of done

- Every confirmed target file uses normal multi-line formatting.
- `node .audit/ui-refactor/check-ui.mjs verify` passes on each unit branch.
- `node --check` passes for every UI JavaScript file.
- CSS token stream and captured pure-function outputs equal the pre-change baseline.
- Each unit lands on its own branch. No commit touches main.
- A decision row records each unit with its verification result.

## Rigor

Medium high. There is no JavaScript test runner in this repo. The harness pins syntax, CSS token stream, `api()`, status classification, table rendering, icon output, and feedback card markup. ASI, template literal whitespace, regex literals, and CSS selector whitespace are the failure modes. Formatting only changes are allowed.

## Throughput checkpoint

- Blocking first steps. Baseline harness and poteto-agent confirmation run before edits. Done.
- Independent workstreams. Each branch edits a disjoint file set. Shared writes are serialized because one working tree is used.
- Shared mutable state. The working tree is shared, so branches are switched one at a time. No parallel writes.
- Smallest safe decomposition. One owner handles the edits. The work is mechanical formatting, so fan-out adds coordination cost without reducing risk.

## Branch units

Pending poteto-agent confirmation. Each unit gets one branch created from the previous unit branch. Each unit ends with the harness verification before the next unit starts.

1. base. Add the harness and decision trail as the shared base branch.
2. Pending confirmation.
3. Pending confirmation.

## Decision trail

`.audit/ui-refactor/decisions.tsv` holds one row per decision. The harness and plan are rerunnable artifacts.
