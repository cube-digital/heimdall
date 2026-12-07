# Conformance cases

This tree holds one known-good case (`clean`) and several deliberately broken cases. Each broken case holds code that a CI gate must reject.
Do not fix the code in a broken case. Do not copy it into production code.

A Dependabot alert on the deliberate `chrono =0.4.19` pin in `vuln-dependency` is expected. Do not "fix" it. Dependabot alerts read manifests and have no path-ignore mechanism.

The same applies to the deliberate `golang.org/x/text v0.3.7` pins in the Go cases `vuln-reachable` and `vuln-unreachable`. They will raise new alerts after merge. Do not "fix" them. The vulnerability gate needs a known-vulnerable version.

Each Rust case directory is a standalone crate. No root `Cargo.toml` exists. No workspace includes a case. Run `cargo` commands inside the case directory.

Each Go case directory is a standalone Go module. No `go.work` file exists. Run `go` commands inside the case directory. The Go cases need `go`, `golangci-lint`, and `govulncheck` on PATH. All cases use one `go` directive (1.24) and a module path of the form `example.com/conformance/<name>`. The `go.sum` files are deliberately committed in `vuln-reachable` and `vuln-unreachable`. `govulncheck` needs them to resolve the pinned `golang.org/x/text v0.3.7`.

## Layout

```
conformance/run.py
conformance/<lang>/cases/<case>/case.toml
conformance/rust/cases/<case>/Cargo.toml
conformance/go/cases/<case>/go.mod
```

The lockfiles of the cases are gitignored, except `conformance/rust/cases/clean/Cargo.lock`. The `rust-ci.yml` positive control in `self-check.yml` runs `cargo test --locked` there, so the lockfile must be committed.

## Run

```
python3 conformance/run.py --list
python3 conformance/run.py --case <id>
python3 conformance/run.py --lang rust
python3 conformance/run.py --lang go
python3 conformance/run.py
python3 conformance/run.py --no-skip --expect-cases 13   # CI
```

Case ids are namespaced as `<lang>/<id>`. `--case` also accepts a bare id when it is unambiguous. `--no-skip` turns every SKIP into a FAIL. `--expect-cases N` fails when the runner discovers a different number of cases. CI uses both, so a deleted case or a missing tool cannot give a green result.

The runner finds cases with the glob `conformance/*/cases/*/case.toml`. It exits 1 when no case exists, unless you pass `--allow-empty`. Only the bootstrap uses that flag. It exits 1 when a check fails. A check is skipped, not failed, only when the runner can prove the tool is absent from clean, plain words. If `cmd` contains any shell metacharacter (`;` `&` `|` `(` `)` `<` `>` `$` backtick `!` `{` `}` `\` newline, or a quote), the check runs. For a `cargo` command, the runner reads `cargo --list` once. If that probe fails, the check runs. A `-` word before the subcommand makes it ambiguous, so the check runs. The runner skips only when `cargo` is not on PATH, or when the plain subcommand (`[a-z0-9][a-z0-9_-]*`) is not in the list. For any other command, the runner skips only when the first word is plain (`[A-Za-z0-9_+.-]+`, no `/`), is not a shell builtin or reserved word, and is not on PATH. A case with no `[[check]]` fails. An empty `cmd` fails.

## case.toml schema

```toml
id = "clippy-lint"
description = "unwrap() on a Result in library code must be rejected by clippy"
gate = "clippy"
tier = "A"            # optional. Only "A" is accepted. Any other value fails.

[[check]]
cmd = "cargo clippy --quiet --all-targets -- -D warnings"
expect = "fail"       # "pass" | "fail"
expect_output = "clippy::unwrap.used"   # regex over combined stdout+stderr. Required when expect = "fail"
```

- An `expect = "pass"` check can pass because the tool did no work. A scanner or an analyser can exit 0 without it scanning anything. When a tool can do that, add an `expect_output` that proves it ran. Example: the `vuln-unreachable` check runs `govulncheck ./...` and asserts `This scan also found [0-9]+ vulnerabilit`. That line appears only when the scan completed and found a vulnerability that the code does not call. The runner does not require this for every pass check. The `clean` case checks are legitimately marker-free.
- `cmd` must begin with the tool name. Do not put an environment variable prefix or shell chaining before it. The skip logic reads the first word. For `cargo`, it also reads each token up to the subcommand.
- `cmd` runs with `shell=True`. Its working directory is the case directory.
- `expect = "fail"` passes when the exit code is non-zero. `expect = "pass"` passes when the exit code is zero.
- `expect_output` is a regex. `re.search` must match the combined stdout and stderr. It is required when `expect = "fail"`: an exit code alone is never accepted, because any crash gives a non-zero exit. Match the tool's verdict, not text that the fixture source also contains.
- Each table accepts only known keys. Case keys: `id`, `description`, `gate`, `tier`, `check`. Check keys: `cmd`, `expect`, `expect_output`. An unknown key fails the case.

The runner needs Python 3.11 or later (`tomllib`). On an older Python, it uses `tomli` if it is installed. Each check has a 900-second time limit. A check that exceeds it fails.

## Binding to the workflows

The `cmd` values of the `clean` case must equal the gate defaults in `.github/workflows/<lang>-ci.yml`. For Rust, `cargo deny <deny-args default>` is the deny command. `conformance/test_run.py` checks this. It also checks that a step runs each gate input. Without it, a workflow default could be weakened and every check would stay green. When you change a gate default, change the `clean` case in the same commit.

## Pinning policy

- Third-party GitHub Actions are pinned by commit SHA.
- Go tools that a workflow installs (`golangci-lint`, `govulncheck`) are pinned by version. Renovate tracks them (see `renovate.json`).
- The Renovate config validator runs through unpinned `npx` in `self-check.yml`.

## Tests

```
python3 conformance/test_run.py
```

The tests use plain `assert`. They mock `PATH` lookups, so they do not depend on the host platform.
