# Heimdall

Central reusable automation for GitHub-hosted projects — the platform that guards what gets tested, reviewed, and deployed.

This repository is intended to be versioned and consumed by application repositories through GitHub reusable workflows.

## Goals

- Standardize CI, security, and release mechanics across projects.
- Keep project repositories small and project-specific.
- Make quality gates enforceable through GitHub rulesets.
- Avoid hiding project context inside the platform repository.

## Repository Layout

```text
.github/workflows/
  python-django-ci.yml       Reusable CI for Django/DRF backends
  claude-pr-review.yml        Reusable custom Claude PR review agent
  security.yml               Reusable dependency/SAST/filesystem security gate
  docker-ecs-release.yml     Reusable Docker build, push, attestation, ECS release
  rust-ci.yml                Reusable CI for Rust: rustfmt, clippy, tests, cargo-deny
  go-ci.yml                  Reusable CI for Go: golangci-lint fmt, go vet, golangci-lint, tests, race tests, govulncheck
  scorecard.yml              Reusable scheduled OpenSSF Scorecard workflow

docs/
  rulesets.md                Recommended GitHub branch/tag rules
  claude-pr-agents.md         How custom Claude PR agents work
  heimdall/              Guides copied into project repos during onboarding
    onboarding.md              Dispatcher: order to read/use the guides below
    QA_TEST_GENERATION_GUIDE.md  How to analyze a repo and generate real tests
    WRAPPER_GENERATION_GUIDE.md  How to generate project-side CI/AGENTS.md wrappers

conformance/
  run.py                     Runner for the conformance suite
  rust/cases/<case>/         Fixture crates that each CI gate must accept or reject
  go/cases/<case>/           Fixture Go modules that each CI gate must accept or reject
                             (see conformance/README.md)

policies/
  dependency-review.yml      Baseline dependency policy
  renovate-base.json         Baseline Renovate config preset
```

## Consumption Model

Application repositories should keep thin wrapper workflows:

```yaml
jobs:
  ci:
    uses: cube-digital/heimdall/.github/workflows/python-django-ci.yml@v1
    with:
      python-version: "3.13"
      install-command: uv sync --frozen
      lint-command: uv run ruff check .
      test-command: uv run pytest
    secrets: inherit
```

The platform owns the process. The project owns the commands, domain instructions, deploy targets, and exceptions.

## Custom Claude PR Review

Projects can opt into a custom AI review agent:

```yaml
jobs:
  claude-review:
    uses: cube-digital/heimdall/.github/workflows/claude-pr-review.yml@v2.0.0
    with:
      instructions-file: AGENTS.md
      review-policy-file: .github/claude/review-policy.yml
      review-profile: strict-backend
      blocking: false
    secrets:
      ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
```

Start with `blocking: false`. Promote to blocking only after the team has measured useful findings versus noise.

## Upgrading from v1

`v2.0.0` has breaking changes to the workflow surface:

- `codex-pr-review.yml` is now `claude-pr-review.yml`.
- The secret `OPENAI_API_KEY` is now `ANTHROPIC_API_KEY`.
- The default of `review-policy-file` moved from `.github/codex/review-policy.yml` to `.github/claude/review-policy.yml`. A project that keeps the old path gets no policy, and no error. Move the file or set `review-policy-file` explicitly.
- Callers must grant `id-token: write`.

`v1` remains available and unchanged for projects that are not ready to move.

## Action Pinning Policy

- GitHub-first-party actions (`actions/*`, `github/codeql-action/*`) stay on major-version tags (e.g. `@v4`). Renovate's `github-actions` group keeps them current.
- Every other third-party action is pinned to a full commit SHA, with the tracked tag noted in a trailing comment (e.g. `docker/build-push-action@<sha> # v6`). Renovate's `helpers:pinGitHubActionDigests` preset keeps these digests current automatically.

## Versioning

Tag stable releases:

```bash
git tag v1.0.0
git push origin v1.0.0
```

Projects should consume pinned tags:

```yaml
uses: cube-digital/heimdall/.github/workflows/python-django-ci.yml@v1.0.0
```

For fast internal iteration, projects may temporarily consume `@main`, but production repositories should pin a release tag.
