# Custom Claude PR Agents

Heimdall supports a custom AI code review layer using `anthropics/claude-code-action`.

The goal is to keep the review agent customizable:

- central workflow owns the GitHub and Claude mechanics
- project repository owns domain rules and high-risk paths
- GitHub rulesets decide whether the result blocks merge

## Architecture

```text
Project PR
  -> project wrapper workflow
  -> central reusable claude-pr-review.yml
  -> anthropics/claude-code-action
  -> Claude reads AGENTS.md, review policy, PR diff
  -> the workflow posts one sticky PR review comment
  -> optional blocking check for P0/P1 findings
```

## Recommended Rollout

Start advisory:

```yaml
blocking: false
```

After two weeks, inspect:

- useful findings
- false positives
- missed issues found by humans
- whether developers acted on comments
- which risk profiles need tuning

Only then consider blocking on P0/P1 findings.

## Security Notes

Use the minimum privileges:

```yaml
permissions:
  contents: read
  pull-requests: write
  issues: write
  id-token: write
```

`id-token: write` is required. A reusable workflow cannot have more
permissions than its caller.

The central workflow uses these Claude CLI controls:

```text
--permission-mode default
--allowedTools "Read,Glob,Grep"
--disallowedTools (Read, Grep, and Glob on /proc, /home, /run, and .git)
```

The model cannot write files, run commands, or post to GitHub. The workflow
posts the comment. The workflow removes `.claude` and `.mcp.json` from the PR
checkout before the review. It fails the job if the review contains the
`ANTHROPIC_API_KEY` value.

Do not expose deployment secrets to this workflow. Keep review separate from release.

## Project Configuration

Each project should keep:

```text
AGENTS.md
.github/claude/review-policy.yml
.github/workflows/claude-review.yml
```

The policy file should describe domain-specific risks, for example:

```yaml
risk_profiles:
  payments:
    paths:
      - src/payments/**
    required_review:
      - webhook signature validation
      - idempotency and replay protection
      - transaction boundaries
      - audit trail
      - duplicate provider event tests
```

