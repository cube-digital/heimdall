# Go Conformance Plan

**Goal:** Extend the conformance suite to Go — seven fixture cases and a reusable `go-ci.yml` — so The Guardian's Go gates are proven to fire, the same way the Rust ones now are.
**Spec:** this plan is self-contained. It builds directly on `docs/relay/plans/2026-12-01-rust-conformance.md`, whose runner, schema and CI wiring already exist.
**Architecture:** `conformance/go/cases/<id>/` mirrors the Rust tree. The runner already discovers `conformance/*/cases/*/case.toml` and namespaces ids as `<lang>/<id>`, so no runner change is needed. A new `go-ci.yml` carries the gates; `self-check.yml` gains a Go toolchain, a raised case count, and a positive control calling `go-ci.yml` against the Go clean case.

## Read this first — the lessons that produced this design

Seven distinct silent-green defects were found during the Rust run. Four shaped this plan directly:

- **F1:** the suite originally tested *cargo*, not The Guardian, because nothing invoked `rust-ci.yml`. Every case command here must equal the corresponding `go-ci.yml` default, and T6 adds a positive control.
- **F3:** a case's `expect_output` must match the **tool's verdict**, never text that appears in the fixture's own source. A compile error quoting the fixture satisfied the old pattern while the linter never ran.
- **F2/F4:** every `expect = "fail"` check needs an `expect_output`. The runner now enforces this and rejects unknown keys, so a typo fails loudly.
- **The `lint-command` trap:** `python-django-ci.yml` made an input required, and the one real consumer escapes it with `lint-command: echo "skipped"`. Every input here is optional with a working default, skippable with an empty string.

## Global Constraints

- All `go-ci.yml` inputs are optional, have a working default, and are skipped when passed an empty string.
- Third-party actions are pinned to a full 40-hex commit SHA with the tracked tag in a trailing comment. First-party `actions/*` stay on major tags. Resolve every SHA at execution time with `gh api repos/<owner>/<repo>/commits/<tag> --jq '.sha'` and confirm 40 hex characters. Never write a SHA you did not resolve.
- First-party actions must not use the `node20` runtime — it was removed from runners on 2026-09-23. Use current majors (`actions/checkout@v7`, `actions/setup-go` at its current major).
- Every workflow gets `concurrency: group: guardian-<name>-${{ github.workflow }}-${{ github.ref }}`, `cancel-in-progress: true`, plus `timeout-minutes`, least-privilege `permissions`, and `persist-credentials: false`.
- Case `cmd` values must begin with the tool name and contain no shell metacharacter, or the runner loses graceful skip. `golangci-lint fmt --diff` is used instead of `gofmt -l` for exactly this reason (see T3).
- Each case directory is a standalone Go module with its own `go.mod`.
- **Verify exit codes directly, never through a pipe.** In zsh, `cmd | head; echo $?` reports the exit code of `head`. Use `cmd >/dev/null 2>&1; echo $?`.

## Verified facts you can rely on

Established by running the real tools on this machine (go 1.27.4, golangci-lint 2.15.0, govulncheck v1.10.0):

- `golangci-lint fmt --diff` exits **1** on unformatted code and **0** when clean. `gofmt -l .` exits **0 even when it lists unformatted files**, which would be a silent-green trap, so it must not be the gate.
- `golang.org/x/text@v0.3.7` carries **GO-2022-1059** (denial of service via a crafted Accept-Language header), reachable through `language.ParseAcceptLanguage`, fixed in v0.3.8.
- govulncheck performs reachability analysis. With that same module required but the vulnerable function never called, it reports "your code doesn't appear to call these" rather than failing. This makes a true reachability negative control possible — something `cargo-audit` cannot express.

## Review Focus

- Does every case command equal the corresponding `go-ci.yml` default? Divergence recreates F1 silently.
- Does each `expect_output` match the tool's verdict rather than the fixture's own source text (F3)?
- Does the race case prove that `-race` is what catches the defect — that is, does plain `go test` genuinely pass on it?
- Does `vuln-unreachable` pass because govulncheck's reachability analysis works, and not merely because the dependency resolved differently or the scan silently failed?
- Is `--expect-cases` raised to the real total, so a vanished Go tree turns CI red?

## Tasks

### T1: `go-ci.yml` reusable workflow

Create `.github/workflows/go-ci.yml`, matching the house style of `rust-ci.yml`.

Inputs — all optional, empty string skips the step:

| input | default |
|---|---|
| `go-version` | `"stable"` |
| `working-directory` | `"."` |
| `fmt-command` | `golangci-lint fmt --diff` |
| `vet-command` | `go vet ./...` |
| `lint-command` | `golangci-lint run` |
| `test-command` | `go test ./...` |
| `race-command` | `go test -race ./...` |
| `vuln-command` | `govulncheck ./...` |

Apply `working-directory` via `defaults.run.working-directory`, using `${{ inputs.working-directory || '.' }}`.

Two jobs:
- `quality` — checkout, `actions/setup-go` (with caching), install `golangci-lint`, then fmt / vet / lint / test / race, each guarded by `if: inputs.<x>-command != ''`.
- `vuln` — checkout, `actions/setup-go`, install govulncheck (`go install golang.org/x/vuln/cmd/govulncheck@latest`), then run `vuln-command`, guarded by `if: inputs.vuln-command != ''`.

Prefer installing `golangci-lint` via a SHA-pinned third-party action over `go install`, which is slow; if you use `golangci/golangci-lint-action`, note it runs the linter itself, so make sure `lint-command` remains the thing that actually executes or drop the action in favour of a pinned binary install. Resolve whichever you choose and state the reasoning in your report.

`race-command` is separate from `test-command` deliberately: the race detector roughly doubles runtime, so a consumer may want it on a schedule rather than every PR. Document that in a comment above the input.

### T2: Go clean negative control

`conformance/go/cases/clean/` — a small, idiomatic, formatted module that must pass every gate. This is the false-positive guard and the canary for a broken toolchain.

- `go.mod`: module `conformance-clean`, a recent `go` directive, no dependencies beyond the standard library if possible.
- A function with real logic — a checked parse returning `(T, error)`, handling empty input, a parse failure and an overflow or boundary case — plus a passing `_test.go` covering each branch. It must not be so trivial that the gates pass vacuously.
- `case.toml` with `gate = "all"` and one check per gate, all `expect = "pass"`: the exact defaults from T1 (`golangci-lint fmt --diff`, `go vet ./...`, `golangci-lint run`, `go test ./...`, `go test -race ./...`, `govulncheck ./...`).

Run `gofmt -w` on it before committing so the formatting gate genuinely passes.

### T3: Go code-defect cases

Three standalone modules, each with one planted defect and one check expecting `fail`:

1. `conformance/go/cases/gofmt-violation/` — badly formatted source (wrong indentation, spacing inside parentheses, a missing blank line). Check: `golangci-lint fmt --diff`, `expect = "fail"`, `expect_output = "^(---|\\+\\+\\+|diff)"` or similar matching the emitted diff. **Do not use `gofmt -l`** — it exits 0 even while listing unformatted files, so the case would report PASS forever. Do not run `gofmt -w` on this case.
2. `conformance/go/cases/lint-issue/` — an unchecked error return (for example `f, _ := os.Open(...)`, or a call whose error is discarded), which golangci-lint's default `errcheck` flags. Check: `golangci-lint run`, `expect = "fail"`, `expect_output = "errcheck"` — match the **linter's name**, not the fixture's source text. Keep the file correctly formatted so this case isolates the linter from the formatter.
3. `conformance/go/cases/failing-test/` — a `_test.go` with a deliberately false assertion, and a comment saying so. Check: `go test ./...`, `expect = "fail"`, `expect_output = "--- FAIL"`. Keep it formatted and lint-clean.

Verify each case fails **only** at its own gate by running the other gates against it.

### T4: Race-condition case

`conformance/go/cases/race-condition/` — this case proves the `-race` flag is load-bearing, which no other case can.

- Source with a genuine data race: two goroutines mutating shared state with no synchronisation, joined by a `sync.WaitGroup`, exercised from a test. Make it reliably detectable rather than timing-dependent.
- `case.toml` with **two** checks:
  1. `go test ./...` — `expect = "pass"`. Plain `go test` does not detect the race.
  2. `go test -race ./...` — `expect = "fail"`, `expect_output = "WARNING: DATA RACE"`.

The pair is the point: together they demonstrate that the defect is invisible without `-race` and caught with it. If check 1 turns out to fail for an unrelated reason, fix the fixture rather than weakening the check, and say so in your report.

### T5: govulncheck cases, including a reachability control

Two modules exercising `govulncheck`, using the verified facts above.

1. `conformance/go/cases/vuln-reachable/`
   - `go.mod` requiring `golang.org/x/text v0.3.7`.
   - Source that actually calls `language.ParseAcceptLanguage`, so the vulnerability is reachable.
   - Check: `govulncheck ./...`, `expect = "fail"`, `expect_output = "GO-[0-9]{4}-[0-9]{4}"`. Match the advisory ID *shape*, not one specific ID — the database changes upstream and this case must not go falsely red. Do not match the word "vulnerability" alone, which also appears in a scan-failure message.

2. `conformance/go/cases/vuln-unreachable/` — the negative control.
   - `go.mod` requiring the same `golang.org/x/text v0.3.7`.
   - Source that imports the module but never calls the vulnerable function.
   - Check: `govulncheck ./...`, `expect = "pass"`.
   - This proves govulncheck's reachability analysis works, which is its entire value over naive version matching. Confirm the exit code is genuinely 0 here and record the real output in your report — if it is non-zero, the case is wrong and must be reworked, not forced.

Commit `go.sum` for both (Go needs it to build, and neither pin is hazardous in the way a Rust lockfile with an advisory would be — but say in your report what `govulncheck` reports for each).

### T6: Wire Go into the platform's own CI

1. `.github/workflows/self-check.yml` — the existing `conformance` job needs Go available, or every Go case will SKIP, and a skipped case is a silently disabled one. Add `actions/setup-go`, `golangci-lint`, and `govulncheck` alongside the existing Rust toolchain.
2. Raise `--expect-cases` from `6` to the real total once all Go cases have landed (6 Rust + 7 Go = **13**; confirm by running `python3 conformance/run.py --list | wc -l` rather than trusting this arithmetic).
3. Add a `go-ci-positive-control` job calling `uses: ./.github/workflows/go-ci.yml` with `working-directory: conformance/go/cases/clean`, passing no command overrides so the workflow's real defaults are exercised. This is the F1 guard.
4. Update `README.md`'s Repository Layout to list `go-ci.yml`, and `docs/rulesets.md` to add the Go job names to the recommended required status checks.

```relay-plan
{
  "slug": "go-conformance",
  "suite": "bash scripts/validate.sh && python3 conformance/run.py && python3 conformance/test_run.py",
  "tasks": [
    {
      "id": "T1", "title": "go-ci.yml reusable workflow", "tier": "mid", "code": "prose", "risk": "medium",
      "files": [".github/workflows/go-ci.yml"], "deps": [],
      "behaviors": ["exposes fmt/vet/lint/test/race/vuln gates with working defaults", "every command input is optional and skippable with an empty string", "runs against a subdirectory via working-directory"],
      "tests": 0,
      "done": "python3 -c \"import yaml; d=yaml.safe_load(open('.github/workflows/go-ci.yml')); o=d.get('on', d.get(True)); i=o['workflow_call']['inputs']; assert all(not v.get('required') for v in i.values()), 'all inputs must be optional'; assert 'working-directory' in i; assert 'concurrency' in d\""
    },
    {
      "id": "T2", "title": "Go clean negative control", "tier": "mid", "code": "prose", "risk": "low",
      "files": ["conformance/go/cases/clean/go.mod", "conformance/go/cases/clean/parse.go", "conformance/go/cases/clean/parse_test.go", "conformance/go/cases/clean/case.toml"], "deps": [],
      "behaviors": ["a clean Go module passes every gate"],
      "tests": 0,
      "done": "python3 conformance/run.py --case go/clean"
    },
    {
      "id": "T3", "title": "Go code-defect cases (fmt, lint, test)", "tier": "mid", "code": "prose", "risk": "low",
      "files": ["conformance/go/cases/gofmt-violation/go.mod", "conformance/go/cases/gofmt-violation/bad.go", "conformance/go/cases/gofmt-violation/case.toml", "conformance/go/cases/lint-issue/go.mod", "conformance/go/cases/lint-issue/lint.go", "conformance/go/cases/lint-issue/case.toml", "conformance/go/cases/failing-test/go.mod", "conformance/go/cases/failing-test/calc.go", "conformance/go/cases/failing-test/calc_test.go", "conformance/go/cases/failing-test/case.toml"], "deps": [],
      "behaviors": ["golangci-lint fmt rejects misformatted source", "errcheck rejects a discarded error", "go test fails on a false assertion"],
      "tests": 0,
      "done": "python3 conformance/run.py --case go/gofmt-violation && python3 conformance/run.py --case go/lint-issue && python3 conformance/run.py --case go/failing-test"
    },
    {
      "id": "T4", "title": "Race-condition case", "tier": "mid", "code": "prose", "risk": "low",
      "files": ["conformance/go/cases/race-condition/go.mod", "conformance/go/cases/race-condition/counter.go", "conformance/go/cases/race-condition/counter_test.go", "conformance/go/cases/race-condition/case.toml"], "deps": [],
      "behaviors": ["plain go test passes on a data race", "go test -race detects it"],
      "tests": 0,
      "done": "python3 conformance/run.py --case go/race-condition"
    },
    {
      "id": "T5", "title": "govulncheck cases with reachability control", "tier": "mid", "code": "prose", "risk": "low",
      "files": ["conformance/go/cases/vuln-reachable/go.mod", "conformance/go/cases/vuln-reachable/go.sum", "conformance/go/cases/vuln-reachable/main.go", "conformance/go/cases/vuln-reachable/case.toml", "conformance/go/cases/vuln-unreachable/go.mod", "conformance/go/cases/vuln-unreachable/go.sum", "conformance/go/cases/vuln-unreachable/main.go", "conformance/go/cases/vuln-unreachable/case.toml"], "deps": [],
      "behaviors": ["govulncheck fails on a reachable vulnerability", "govulncheck passes when the same vulnerability is unreachable"],
      "tests": 0,
      "done": "python3 conformance/run.py --case go/vuln-reachable && python3 conformance/run.py --case go/vuln-unreachable"
    },
    {
      "id": "T6", "title": "Wire Go into self-check and docs", "tier": "mid", "code": "prose", "risk": "medium",
      "files": [".github/workflows/self-check.yml", "README.md", "docs/rulesets.md"], "deps": ["T1", "T2", "T3", "T4", "T5"],
      "behaviors": ["the platform's own CI runs the Go cases with a real Go toolchain", "a positive control exercises go-ci.yml's real defaults", "the expected case count covers both languages"],
      "tests": 0,
      "done": "python3 -c \"import yaml; d=yaml.safe_load(open('.github/workflows/self-check.yml')); assert 'go-ci-positive-control' in d['jobs']\" && grep -q 'expect-cases 13' .github/workflows/self-check.yml && grep -q 'go-ci.yml' README.md && bash scripts/validate.sh && python3 conformance/run.py --no-skip --expect-cases 13"
    }
  ]
}
```
