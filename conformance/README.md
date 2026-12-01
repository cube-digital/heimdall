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

The runner finds cases with the glob `conformance/rust/cases/*/case.toml`. It exits 0 when no case exists. It exits 1 when a check fails. A check is skipped, not failed, when its tool is not installed. For `cargo <sub>`, the tool is the `cargo-<sub>` binary.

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

- `cmd` runs with `shell=True`. Its working directory is the case directory.
- `expect = "fail"` passes when the exit code is non-zero. `expect = "pass"` passes when the exit code is zero.
- `expect_output` is optional. If set, `re.search` must match the combined stdout and stderr.

The runner needs Python 3.11 or later (`tomllib`).
