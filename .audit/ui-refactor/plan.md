# UI readability refactor plan

## User goal

Refactor the reviewed UI files so a reader can follow them. Remove minification. Split the work into branches. A poteto-agent confirmed the target list before edits. No behavior change. The user reviews after returning.

The confirmation is saved in `confirmation.md`.

## Definition of done

- Every confirmed target file uses normal multi-line formatting.
- `node .audit/ui-refactor/check-ui.mjs verify` passes on every branch.
- `node --check` passes for every UI JavaScript file.
- CSS token stream and captured pure-function outputs equal the pre-change baseline.
- Cache busters match `expected-cache-busters.json` on the final branch.
- Each unit landed on its own branch. No commit touched main.
- A decision row records each unit with its verification result.

## Rigor

Medium high. There is no JavaScript test runner in this repo. The harness pins syntax, CSS token stream, `api()`, status classification, table rendering, icon output, and feedback card markup. A second script pins the clock and render order in `dashboard.js`. ASI, template literal whitespace, regex literals, and CSS selector whitespace were the failure modes. Formatting only changes were allowed.

## Throughput checkpoint

- Blocking first steps. Baseline harness and poteto-agent confirmation ran before edits. Done.
- Independent workstreams. Each branch edits a disjoint file set. Shared writes were serialized because one working tree was used.
- Shared mutable state. The working tree was shared, so branches were switched one at a time. No parallel writes.
- Smallest safe decomposition. One owner handled the edits. The work was mechanical formatting, so fan-out would add coordination cost without reducing risk.

## Branches

Base branch `refactor/ui-readability-base` holds the harness, baseline, decision log, and plan. Each later branch holds one unit and branches from the previous one.

1. `refactor/ui-api-readable`: expanded `api.js`. Bumped its import URL.
2. `refactor/ui-app-readable`: split the two bootstrap imports. Bumped the entry script URL.
3. `refactor/ui-icons-readable`: expanded the three icon objects. Aligned both importers on one cache URL.
4. `refactor/ui-status-readable`: expanded token artifacts and decoded Thai reason strings in `accountStatus.js`.
5. `refactor/ui-css-base-layout`: formatted `base-layout.css`. Fixed the CSS gate to ignore `?v=` values.
6. `refactor/ui-css-navigation`: formatted `navigation.css`.
7. `refactor/ui-css-controls-tables`: formatted `controls-tables.css`.
8. `refactor/ui-css-theme-overrides`: formatted the minified first line of `theme-overrides.css`.
9. `refactor/ui-css-nested-navigation`: formatted `nested-navigation.css`.
10. `refactor/ui-css-reference-sidebar`: formatted `reference-sidebar.css`.
11. `refactor/ui-dashboard-render-readable`: expanded the clock and `render()` comma chains. Added `check-dashboard.mjs`.

## Rejected scope

- A whole-file rewrite of `dashboard.js`. Only lines 190-206 and 1195-1213 changed.
- Reformatting `ui/dashboard.css`. It is already readable.
- The pre-existing comments flagged by the comment reviewer. They are byte-identical to main and outside this diff.

## Gate correction

The first CSS unit taught the pin to ignore `?v=` values because the pin flagged an intentional cache bump. That weakened the pin. A later commit added `expected-cache-busters.json` and a strict comparison against it. The structural comparison still ignores `?v=`.

## Decision trail

`decisions.tsv` is append-only. Wrong cells are superseded by later rows. `verification.txt` records the branch sweep and CI results.
