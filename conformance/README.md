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

The runner finds cases with the glob `conformance/rust/cases/*/case.toml`. It exits 1 when no case exists, unless you pass `--allow-empty`. Only the bootstrap uses that flag. It exits 1 when a check fails. A check is skipped, not failed, when its tool is not installed. For a `cargo` command, the runner reads `cargo --list` once. It takes the first word after `cargo` that does not start with `+` as the subcommand. If a word that starts with `-` comes first, the subcommand is ambiguous and the check runs. It skips the check only when `cargo` is missing, or when the subcommand is clear and not in the list. The list includes built-in and external subcommands. For any other command, the runner skips only when the first word has no `=` and is not on PATH. A case with no `[[check]]` fails. An empty `cmd` fails.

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
