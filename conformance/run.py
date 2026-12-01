#!/usr/bin/env python3
"""Conformance runner. Discovers conformance/rust/cases/*/case.toml and runs each check."""
import argparse
import glob
import os
import re
import shlex
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECK_TIMEOUT = 900  # seconds per check
CASES_GLOB = os.path.join(ROOT, "conformance", "rust", "cases", "*", "case.toml")


def load_toml(path):
    try:
        import tomllib
    except ImportError:
        try:
            import tomli as tomllib
        except ImportError:
            sys.exit("error: Python 3.11+ (tomllib) is required to read case.toml")
    with open(path, "rb") as f:
        return tomllib.load(f)


def load_cases():
    cases = []
    for path in sorted(glob.glob(CASES_GLOB)):
        data = load_toml(path)
        data.setdefault("id", os.path.basename(os.path.dirname(path)))
        data["_dir"] = os.path.dirname(path)
        cases.append(data)
    return cases


_CARGO_PROBED = False
_CARGO_SUBS = None


def cargo_subcommands():
    """Return the set of cargo subcommands from `cargo --list`, or None when unknown.

    None means the probe failed (non-zero exit, timeout, or no parsable output).
    Cached for the run, so the probe runs once.
    """
    global _CARGO_PROBED, _CARGO_SUBS
    if not _CARGO_PROBED:
        _CARGO_PROBED = True
        subs = set()
        try:
            proc = subprocess.run(
                ["cargo", "--list"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                text=True, errors="replace", timeout=60,
            )
            ok = proc.returncode == 0
            out = proc.stdout or ""
        except (OSError, subprocess.SubprocessError):
            ok, out = False, ""
        in_section = False
        for line in out.splitlines():
            if line.strip() == "Installed Commands:":
                in_section = True
            elif in_section and line[:1].isspace() and line.strip():
                subs.add(line.split()[0])
            elif in_section and line.strip():
                in_section = False
        _CARGO_SUBS = subs if ok and subs else None
    return _CARGO_SUBS


SHELL_META = set(";&|()<>$`!{}\\\n\"'")
SHELL_WORDS = {"cd", "export", "set", "source", ".", "exit", "if", "then", "fi",
               "time", "eval", "exec"}
PLAIN_TOOL = re.compile(r"^[A-Za-z0-9_+.-]+$")
PLAIN_SUB = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


def missing_tool(cmd):
    """Return a skip reason when absence is proven, else None (run the command).

    A skip needs clean, plain-word proof of absence. Any shell syntax or
    ambiguity means run the command.
    """
    if any(ch in SHELL_META for ch in cmd):
        return None
    tokens = cmd.split()
    if not tokens:
        return None
    first = tokens[0]
    if first != "cargo":
        if (PLAIN_TOOL.match(first) and first not in SHELL_WORDS
                and shutil.which(first) is None):
            return "%s not found on PATH" % first
        return None
    if shutil.which("cargo") is None:
        return "cargo not found on PATH"
    for tok in tokens[1:]:
        if tok.startswith("-"):
            return None  # a flag may take a value: subcommand is ambiguous
        if tok.startswith("+"):
            continue
        if not PLAIN_SUB.match(tok):
            return None
        subs = cargo_subcommands()
        if subs is None or tok in subs:
            return None  # list unknown, or subcommand known: run
        return "%s is not a cargo subcommand" % tok
    return None


def run_check(case, check):
    """Return (status, detail). status is PASS, FAIL or SKIP."""
    cmd = check["cmd"]
    expect = check.get("expect", "pass")
    if not isinstance(cmd, str) or not cmd.strip():
        return "FAIL", "empty cmd"
    reason = missing_tool(cmd)
    if reason:
        return "SKIP", reason
    try:
        proc = subprocess.run(
            cmd, shell=True, cwd=case["_dir"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, errors="replace", timeout=CHECK_TIMEOUT,
        )
    except subprocess.TimeoutExpired as e:
        partial = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        tail = "\n".join(partial.splitlines()[-20:])
        return "FAIL", "timed out after %ds\n--- last 20 lines ---\n%s" % (CHECK_TIMEOUT, tail)
    out = proc.stdout or ""
    problems = []
    if expect == "fail" and proc.returncode == 0:
        problems.append("expected non-zero exit, got 0")
    elif expect == "pass" and proc.returncode != 0:
        problems.append("expected exit 0, got %d" % proc.returncode)
    elif expect not in ("pass", "fail"):
        problems.append("invalid expect %r" % expect)
    pattern = check.get("expect_output")
    if pattern and not re.search(pattern, out):
        problems.append("output did not match /%s/" % pattern)
    if not problems:
        return "PASS", ""
    tail = "\n".join(out.splitlines()[-20:])
    return "FAIL", "; ".join(problems) + "\n--- last 20 lines ---\n" + tail


def run_case(case):
    """Return a list of (status, detail) for the case, one per check."""
    checks = case.get("check", [])
    if not checks:
        return [("FAIL", "case %s declares no [[check]]" % case["id"])]
    return [run_check(case, check) for check in checks]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--list", action="store_true", help="print case ids and exit")
    ap.add_argument("--case", help="run one case by id")
    ap.add_argument("--allow-empty", action="store_true",
                    help="exit 0 when no case is found (bootstrap only)")
    args = ap.parse_args()

    cases = load_cases()
    if args.list:
        for c in cases:
            print(c["id"])
        return 0
    if args.case:
        cases = [c for c in cases if c["id"] == args.case]
        if not cases:
            print("error: no case with id %r" % args.case, file=sys.stderr)
            return 2
    if not cases:
        print("0 cases found")
        if args.allow_empty:
            return 0
        print("error: no cases found; pass --allow-empty only for bootstrap", file=sys.stderr)
        return 1

    counts = {"PASS": 0, "FAIL": 0, "SKIP": 0}
    skipped = []
    for case in cases:
        for status, detail in run_case(case):
            counts[status] += 1
            print("%s %s %s" % (status, case["id"], case.get("gate", "-")))
            if status == "SKIP":
                skipped.append("%s (%s)" % (case["id"], detail))
            elif status == "FAIL":
                print(detail)
    print("summary: %d PASS, %d FAIL, %d SKIP" % (counts["PASS"], counts["FAIL"], counts["SKIP"]))
    for s in skipped:
        print("  skipped: " + s)
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
