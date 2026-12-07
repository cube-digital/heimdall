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
  -> Claude posts one sticky PR review comment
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
```

The central workflow uses:

```yaml
sandbox: read-only
safety-strategy: drop-sudo
```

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

