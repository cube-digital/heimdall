# Conformance cases

This tree is deliberately broken. Each case holds code that a CI gate must reject.
Do not fix the code in a case. Do not copy it into production code.

Each case directory is a standalone crate. No root `Cargo.toml` exists. No workspace includes a case. Run `cargo` commands inside the case directory.

## Layout

```
conformance/run.py
conformance/rust/cases/<case>/case.toml
conformance/rust/cases/<case>/Cargo.toml
```

## Run

```
python3 conformance/run.py --list
python3 conformance/run.py --case <id>
python3 conformance/run.py
```

The runner finds cases with the glob `conformance/rust/cases/*/case.toml`. It exits 1 when no case exists, unless you pass `--allow-empty`. Only the bootstrap uses that flag. It exits 1 when a check fails. A check is skipped, not failed, only when the runner can prove the tool is absent from clean, plain words. If `cmd` contains any shell metacharacter (`;` `&` `|` `(` `)` `<` `>` `$` backtick `!` `{` `}` `\` newline, or a quote), the check runs. For a `cargo` command, the runner reads `cargo --list` once. If that probe fails, the check runs. A `-` word before the subcommand makes it ambiguous, so the check runs. The runner skips only when `cargo` is not on PATH, or when the plain subcommand (`[a-z0-9][a-z0-9_-]*`) is not in the list. For any other command, the runner skips only when the first word is plain (`[A-Za-z0-9_+.-]+`, no `/`), is not a shell builtin or reserved word, and is not on PATH. A case with no `[[check]]` fails. An empty `cmd` fails.

## case.toml schema

```toml
id = "clippy-lint"
description = "unwrap() on a Result in library code must be rejected by clippy"
gate = "clippy"
tier = "A"            # A = exit-code assertable; B = SARIF-based, not yet implemented

[[check]]
cmd = "cargo clippy --quiet --all-targets -- -D warnings"
expect = "fail"       # "pass" | "fail"
expect_output = "unwrap"   # optional regex over combined stdout+stderr
```

- `cmd` must begin with the tool name. Do not put an environment variable prefix or shell chaining before it. The runner reads only the first word.
- `cmd` runs with `shell=True`. Its working directory is the case directory.
- `expect = "fail"` passes when the exit code is non-zero. `expect = "pass"` passes when the exit code is zero.
- `expect_output` is optional. If set, `re.search` must match the combined stdout and stderr.

The runner needs Python 3.11 or later (`tomllib`). On an older Python, it uses `tomli` if it is installed. Each check has a 900-second time limit. A check that exceeds it fails.

## Tests

```
python3 conformance/test_run.py
```

The tests use plain `assert`. They mock `PATH` lookups, so they do not depend on the host platform.
