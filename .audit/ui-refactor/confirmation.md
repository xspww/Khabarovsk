# Target confirmation from poteto-agent

Session `ses_d7734d490ffeiWPGsv3FEUr5iC`, read-only, no edits and no git writes.

The user asked for the reviewed UI to be de-minified into readable code with behavior unchanged, split into branches, and confirmed point by point before implementation.

## Verdicts

- Confirmed. `ui/runtime/api.js:1` is one physical line of 434 bytes. It holds `apiToken()` and `export async function api(t,e="GET",n)`.
- Confirmed but trivial. `ui/app.js:1` is one line of 86 bytes with two imports.
- Confirmed. `ui/components/icons.js:1` is one line of 13362 bytes. It holds the icon alias map, the icon map, the viewbox map, and three functions.
- Partially confirmed. `ui/runtime/accountStatus.js:8-70` and `:71-107` already hold one keyword per line. The file has token artifacts at `:155`, `:191`, `:192`, `:196`, `:249`, `:250` and Thai escapes at `:44-69` and `:101-106`.
- Confirmed for six files. `ui/styles/base-layout.css:1`, `navigation.css:1`, `controls-tables.css:1-2`, `nested-navigation.css:1`, `reference-sidebar.css:1`, and `theme-overrides.css:1`. Rejected `ui/dashboard.css` because `:1-318` is already formatted.
- Confirmed but bounded. `ui/app/dashboard.js` has comma chains at `:190-206`, `:820-924`, `:925-956`, `:1163-1194`, `:1195-1213`, `:1214-1229`, and `:1319-1325`. A whole-file rewrite was rejected.

## Ranking

1. CSS minified set. Largest gain, lowest risk.
2. `ui/components/icons.js:1`.
3. `ui/runtime/accountStatus.js` token artifacts and Thai escapes.
4. `ui/app/dashboard.js:1195-1213` and `:190-206`.
5. `ui/runtime/api.js:1`.
6. `ui/app.js:1`.

## Do not touch

- SVG strings in `ui/components/icons.js:1` must stay byte-identical.
- The `solarIcon` template literal and the `querySelector` selector strings must stay byte-identical.
- CSS selector and value whitespace and rule order must stay unchanged.
- Template literal whitespace in `ui/app/dashboard.js:205`, `:1228-1229`, and `:1308-1310` must stay unchanged.
- `!1 !==` and `!0` must be substituted as tokens, not simplified to truthiness.
- `ui/index.html:1` needs exact string replacement.
- `ui/components/feedback.js:1` imports `icons.js` without a query, so a cache bump in `dashboard.js` alone leaves that path stale.

## Branch units recommended

- One branch per de-minified JS file.
- One branch per minified stylesheet.
- Bounded dashboard sections only.
- Each unit ends with `node --check` or a computed-style comparison before the next starts.

## Missed target

`ui/styles/theme-overrides.css:1` holds the whole base override set. Format line 1 only and keep the comments below it.

## Principles applied by the agent

Minimize Reader Load set the ranking. Laziness Protocol rejected the dashboard whole-file rewrite. Sequence Work into Verifiable Units shaped the branch split. Guard the Context Window kept the report compact.
