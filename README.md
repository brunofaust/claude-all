# claude-all

Agents, skills, and hooks that customize Claude Code and Codex — install them into any project with one command.

## Requirements

Python 3.12+, [uv](https://docs.astral.sh/uv/), and the `claude` CLI.

## Install

```bash
uv tool install git+https://github.com/brunofaust/claude-all.git
```

Then, inside any project:

```bash
claude-all
```

This opens an interactive picker — choose items, then install them user-wide or just for this project. When available, selected items are installed for Claude Code and Codex. Companion instructions are added to Claude's `CLAUDE.md` and Codex's `AGENTS.md`.

Injected instructions are compact model-facing triggers and safety constraints.
Resource descriptions guide selection; detailed procedures stay in the agent or
skill and load when needed. Tests cap the full rendered instruction catalog at
15,500 bytes, including ownership markers. Reinstalling replaces managed blocks
while preserving personal content and existing `AGENTS.md` → `CLAUDE.md` symlinks.

Claude Code artifacts are the source of truth: agent models, skill names, hook events,
and hook timeouts use Claude's native contracts. The installer converts only the
Codex-facing artifacts, skips Claude-only approval hooks there, and removes their
legacy Codex wiring on upgrade. A skill's `SKILL.md` frontmatter name is canonical;
historical directory-name filters remain accepted and migrate to that canonical name
(`claude-hooks`, for example, remains a filter alias for `hook-authoring`).

`claude-all --rebuild` regenerates the Codex agents already installed by
`claude-all`, directly into `~/.codex/agents`. It preserves the enabled-agent set;
normal installs generate only their selected agents. It never replaces the
`agents` directory or modifies agents it does not own.

`claude-all` never installs either CLI. If one host is not available, it installs the other and reports the skipped host.

Prefer scripting it? Skip the picker:

```bash
claude-all --version                   # print the installed claude-all version
claude-all --list                      # see everything available
claude-all --all --user agents aws     # install all AWS agents, user-wide
claude-all --all --project skills      # install all skills, this project only
```

Update anytime with `uv tool upgrade claude-all`.

### Plugin marketplace (Claude Code, claude.ai and Codex)

This repo is also a plugin marketplace with **one plugin per agent, skill, hook and instruction**, so you install only
the ones you want and don't need the `claude-all` CLI:

```bash
# Claude Code (inside a session, `/plugin` opens the same list as a picker)
claude plugin marketplace add brunofaust/claude-all
claude plugin install seo@claude-all   # one plugin per command

# Codex
codex plugin marketplace add brunofaust/claude-all
codex plugin add seo@claude-all
```

On claude.ai, use **Customize → Plugins → Add marketplace** with `brunofaust/claude-all`. Plugins
turned on there also load in Claude Code cloud sessions; ones installed with `claude plugin
install` stay on that machine.

What differs from the CLI installer:

| | Marketplace | CLI installer |
| --- | --- | --- |
| Names | Prefixed: `/seo:seo`, `git-runner:git-runner` | Plain: `/seo`, `git-runner` |
| `CLAUDE.md`/`AGENTS.md` snippets | Added to the context by a `SessionStart` hook; [Instructions](#instructions) also reach subagents through `SubagentStart` | Written into the file |
| Related resources | Only what you pick is installed; each description lists what it works with | Installed automatically |
| Codex | No agents (Codex plugins can't carry them); hooks run after you trust them | Agents included |
| [Plugins](#plugins), [MCPs](#mcps) and [Tools](#tools) | Not available | Installed |

Use one or the other for a given resource: with both, its hooks run twice.

### Git hooks for your project (prek / pre-commit)

Several skills ship checkers (Pydantic contracts, mock drift, junk-drawer modules, migration
SQL, Lambda/ECS Terraform, …). This repo is also a **prek/pre-commit hook repo**
([`.pre-commit-hooks.yaml`](.pre-commit-hooks.yaml)), so a project runs them pinned to a
release — locally and in CI, with no copied scripts. In each project:

```bash
claude-all --install-hooks --dry-run   # show which hooks apply and the diff
claude-all --install-hooks             # write it (asks first; --yes to skip)
prek install && prek run --all-files
```

It offers only the hooks of the skills you installed, fills each hook's args from the
project layout (`src/`, package name, `tests/unit`, `alembic/versions`, `infra/`), and writes
one managed block into `prek.toml` or `.pre-commit-config.yaml` (created as `prek.toml` if
neither exists). Your own hooks outside the markers are never touched. Re-run it after
`uv tool upgrade claude-all` to bump the pinned `rev`. Options: `--hook <id>` enables an
optional hook, `--rev <tag>` pins another release.

The managed block looks like:

```toml
# >>> claude-all hooks (managed by `claude-all --install-hooks`; don't edit) >>>
[[repos]]
repo = "https://github.com/brunofaust/claude-all"
rev = "v0.17.0"
hooks = [
  { id = "model-contract", args = ["src"] },
  { id = "junk-drawer", args = ["src"] },
]
# <<< claude-all hooks <<<
```

**Existing codebase with debt?** Ratchet instead of a big-bang cleanup. Seed a baseline once,
then put the same `--baseline` in the hook's args:

```bash
claude-all-check junk-drawer --baseline junk_drawer_baseline.txt --update src   # seed, commit it
# prek.toml:  { id = "junk-drawer", args = ["--baseline", "junk_drawer_baseline.txt", "src"] }
```

New findings fail, baselined ones pass, and a fixed finding must be deleted from the file, so
the baseline only shrinks (see [regression-gates](src/claude_all/skills/generic/regression-gates/SKILL.md)).

### Removing things

```bash
claude-all --prune                     # drop installs the repo no longer ships
claude-all --uninstall                 # reverse EVERY recorded install
claude-all --uninstall agents aws      # or just the ones matching a filter
```

`--uninstall` prints the full plan and asks before it removes anything (`--yes` skips the
prompt; a non-TTY run answers *no* by default, so a piped invocation can't wipe a setup by
accident). It removes resource symlinks only while they still point to the source this
tool recorded, plus the `CLAUDE.md`/`AGENTS.md` blocks it injected, its `settings.json`
hook entries and the MCP servers it registered at user scope — **replaced symlinks and
hand-written content outside those markers are left alone**, and a `tools`/`plugins` record
is forgotten without touching the real binary.

It does not remove the CLI itself; finish with `uv tool uninstall claude-all`.

**Developing on this repo?**

```bash
git clone https://github.com/brunofaust/claude-all.git
cd claude-all
uv sync --dev
uv run claude-all   # picks up local edits immediately
```

## Agents

Subagents Claude Code delegates to for specific jobs. Haiku 5.5 for mechanical work, Sonnet 5.5 for judgment calls.

### Generic

| Agent | Model | What it does |
| --- | --- | --- |
| [`code-quality`](src/claude_all/agents/generic/code-quality/agent.md) | haiku | Runs all available linters and reports the results. |
| [`bug-hunter`](src/claude_all/agents/generic/bug-hunter/agent.md) | sonnet | Hunts for real bugs in a given part of the code — not style. |
| [`diff-weakening-auditor`](src/claude_all/agents/generic/diff-weakening-auditor/agent.md) | sonnet | Checks a diff for changes that make gates pass by loosening them (deleted asserts, new skips, baseline growth). |
| [`lint-fixer`](src/claude_all/agents/generic/lint-fixer/agent.md) | sonnet | Fixes lint/type errors that `code-quality` found. |
| [`git-committer`](src/claude_all/agents/generic/git-committer/agent.md) | haiku | Stages, commits, and optionally pushes your changes. |
| [`git-runner`](src/claude_all/agents/generic/git-runner/agent.md) | haiku | Reads git log, diff, status, blame. |
| [`log-filter`](src/claude_all/agents/generic/log-filter/agent.md) | haiku | Filters and summarizes logs you already have. |
| [`docs-updater`](src/claude_all/agents/generic/docs-updater/agent.md) | sonnet | Updates README/CLAUDE.md after a code change. |
| [`docker-runner`](src/claude_all/agents/generic/docker-runner/agent.md) | haiku | Builds, runs, and inspects Docker containers. |
| [`docker-log-inspector`](src/claude_all/agents/generic/docker-log-inspector/agent.md) | haiku | Reads container logs and diagnoses a crash. |
| [`frontend-builder`](src/claude_all/agents/generic/frontend-builder/agent.md) | haiku | Runs your frontend build and reports the result. |
| [`gh-runner`](src/claude_all/agents/generic/gh-runner/agent.md) | haiku | Reads PRs, issues, and CI runs from GitHub. |
| [`http-runner`](src/claude_all/agents/generic/http-runner/agent.md) | haiku | Makes HTTP requests and checks the response. |
| [`email-inspector`](src/claude_all/agents/generic/email-inspector/agent.md) | haiku | Searches and summarizes your email. |
| [`e2e-scenario-runner`](src/claude_all/agents/generic/e2e-scenario-runner/agent.md) | haiku | Runs a multi-step scenario across services and reports pass/fail. |
| [`git-audit`](src/claude_all/agents/generic/git-audit/agent.md) | haiku | Reports which branches and worktrees are safe to remove. |
| [`git-cleanup`](src/claude_all/agents/generic/git-cleanup/agent.md) | haiku | Cleans up branches and worktrees at the end of a session. |
| [`repo-cleaner`](src/claude_all/agents/generic/repo-cleaner/agent.md) | haiku | Removes build artifacts, caches, and empty folders. |
| [`env-audit`](src/claude_all/agents/generic/env-audit/agent.md) | haiku | Checks whether a deployed environment is behind the code. |
| [`env-sync`](src/claude_all/agents/generic/env-sync/agent.md) | sonnet | Brings a dev/staging environment up to date, with your approval. |
| [`code-review-graph-analyst`](src/claude_all/agents/generic/code-review-graph-analyst/agent.md) | haiku | Risk-scores diffs, finds dead code, hub/bridge nodes, surprise-scoring, knowledge gaps via the code-review-graph MCP server. |

### AWS

| Agent | Model | What it does |
| --- | --- | --- |
| [`cloudwatch-inspector`](src/claude_all/agents/aws/cloudwatch-inspector/agent.md) | haiku | Reads CloudWatch logs and metrics. |
| [`s3-inspector`](src/claude_all/agents/aws/s3-inspector/agent.md) | haiku | Inspects S3 buckets and objects. |
| [`iam-auditor`](src/claude_all/agents/aws/iam-auditor/agent.md) | haiku | Reviews IAM roles and policies. |
| [`sqs-monitor`](src/claude_all/agents/aws/sqs-monitor/agent.md) | haiku | Checks SQS queue depth and DLQs. |
| [`dynamodb-inspector`](src/claude_all/agents/aws/dynamodb-inspector/agent.md) | haiku | Reads DynamoDB tables. |
| [`step-functions-tracer`](src/claude_all/agents/aws/step-functions-tracer/agent.md) | haiku | Traces a Step Functions run and finds what failed. |
| [`ecr-manager`](src/claude_all/agents/aws/ecr-manager/agent.md) | haiku | Lists and prunes ECR images. |
| [`cost-explorer`](src/claude_all/agents/aws/cost-explorer/agent.md) | haiku | Reports AWS spend by service, tag, or time. |
| [`cost-audit-runner`](src/claude_all/agents/aws/cost-audit-runner/agent.md) | sonnet | Finds idle or wasted AWS resources. |
| [`terraform-deployer`](src/claude_all/agents/aws/terraform-deployer/agent.md) | haiku | Runs `terraform plan`/`apply` with your approval. |
| [`terraform-reviewer`](src/claude_all/agents/aws/terraform-reviewer/agent.md) | sonnet | Reviews Terraform for security and cost issues. |
| [`cloudformation-deployer`](src/claude_all/agents/aws/cloudformation-deployer/agent.md) | haiku | Deploys CloudFormation stacks with your approval. |
| [`cloudformation-reviewer`](src/claude_all/agents/aws/cloudformation-reviewer/agent.md) | sonnet | Reviews CloudFormation templates for risk. |
| [`aws-events-scheduler`](src/claude_all/agents/aws/aws-events-scheduler/agent.md) | haiku | Manages EventBridge rules and Scheduler schedules. |
| [`dynamodb-mutator`](src/claude_all/agents/aws/dynamodb-mutator/agent.md) | sonnet | Writes to DynamoDB — only with your confirmation. |
| [`secrets-fetcher`](src/claude_all/agents/aws/secrets-fetcher/agent.md) | haiku | Looks up a secret in Secrets Manager — never prints the value. |
| [`aws-lambda-deployer`](src/claude_all/agents/aws/aws-lambda-deployer/agent.md) | haiku | Deploys and invokes Lambda functions. |
| [`ecs-inspector`](src/claude_all/agents/aws/ecs-inspector/agent.md) | haiku | Reads ECS task and service state. |

### Databases

| Agent | Model | What it does |
| --- | --- | --- |
| [`postgres-query`](src/claude_all/agents/databases/postgres-query/agent.md) | haiku | Runs read-only SQL against any Postgres, including AWS RDS/Aurora. |

### Python

| Agent | Model | What it does |
| --- | --- | --- |
| [`python-refactorer`](src/claude_all/agents/python/python-refactorer/agent.md) | sonnet | Proposes modern-Python refactors — doesn't apply them. |
| [`python-deps`](src/claude_all/agents/python/python-deps/agent.md) | haiku | Installs, updates, and locks Python dependencies. |
| [`migration-reviewer`](src/claude_all/agents/python/migration-reviewer/agent.md) | sonnet | Reviews an Alembic migration for safety. |
| [`python-module-migrator`](src/claude_all/agents/python/python-module-migrator/agent.md) | haiku | Moves a Python module and fixes every import. |
| [`test-author`](src/claude_all/agents/python/test-author/agent.md) | sonnet | Writes unit tests to close a coverage gap. |

### Web

| Agent | Model | What it does |
| --- | --- | --- |
| [`seo-runner`](src/claude_all/agents/web/seo-runner/agent.md) | haiku | Runs a live SEO audit against a URL. |
| [`seo-reviewer`](src/claude_all/agents/web/seo-reviewer/agent.md) | sonnet | Reviews SEO in your page source before deploy. |

### Support

| Agent | Model | What it does |
| --- | --- | --- |
| [`debugger`](src/claude_all/agents/support/debugger/agent.md) | sonnet | Finds the root cause of a bug or failing test. |
| [`incident-responder`](src/claude_all/agents/support/incident-responder/agent.md) | sonnet | Investigates a production incident across services. |
| [`test-runner`](src/claude_all/agents/support/test-runner/agent.md) | haiku | Runs your test suite and reports results. |
| [`friction-analyzer`](src/claude_all/agents/support/friction-analyzer/agent.md) | sonnet | Reads a session transcript and proposes a fix for what went wrong. |
| [`lessons-extractor`](src/claude_all/agents/support/lessons-extractor/agent.md) | sonnet | Reads merged PRs and proposes guardrails for recurring bugs. |

## Skills

Reusable know-how Claude loads on demand — a checklist, a workflow, or a style guide.

### Python

| Skill | What it does |
| --- | --- |
| [brunofaust-python-style](src/claude_all/skills/python/brunofaust-python-style/SKILL.md) | Modern Python style rules Claude follows when writing your code. |
| [alembic-migration](src/claude_all/skills/python/alembic-migration/SKILL.md) | Rules and patterns for writing Alembic migrations. |
| [python-module-migration](src/claude_all/skills/python/python-module-migration/SKILL.md) | How to safely move a Python module and fix imports. |

### Frontend

`brunofaust-frontend-style` is the entry point — it pulls in the four vendored skills below automatically.

| Skill | What it does |
| --- | --- |
| [brunofaust-frontend-style](src/claude_all/skills/frontend/brunofaust-frontend-style/SKILL.md) | Modern React/frontend rules Claude follows when writing your code. |
| [vercel-react-best-practices](src/claude_all/skills/frontend/react-best-practices/SKILL.md) *(vendored)* | React/Next.js performance patterns. |
| [vercel-composition-patterns](src/claude_all/skills/frontend/composition-patterns/SKILL.md) *(vendored)* | Cleaner ways to compose React components. |
| [vercel-react-view-transitions](src/claude_all/skills/frontend/react-view-transitions/SKILL.md) *(vendored)* | Animate route and state changes with the View Transition API. |
| [web-design-guidelines](src/claude_all/skills/frontend/web-design-guidelines/SKILL.md) *(vendored)* | UI/UX/accessibility review checklist. |

### AWS

| Skill | What it does |
| --- | --- |
| [aws-architecture](src/claude_all/skills/aws/aws-architecture/SKILL.md) | Patterns for Lambda, SQS/SNS/EventBridge, DynamoDB, Step Functions. |
| [aws-debug-loop](src/claude_all/skills/aws/aws-debug-loop/SKILL.md) | How to debug a failing AWS dev environment step by step. |
| [aws-cost-optimization](src/claude_all/skills/aws/aws-cost-optimization/SKILL.md) | Playbook for cutting AWS spend. |

### Web

| Skill | What it does |
| --- | --- |
| [seo](src/claude_all/skills/web/seo/SKILL.md) | SEO, GEO, and AEO checklist for pages and content. |

### Generic

| Skill | What it does |
| --- | --- |
| [adversarial-verification](src/claude_all/skills/generic/adversarial-verification/SKILL.md) | Don't say "it works" without running it and showing the output. |
| [code-review-discipline](src/claude_all/skills/generic/code-review-discipline/SKILL.md) | Shared format and verdict rules for any review task. |
| [prek](src/claude_all/skills/generic/prek/SKILL.md) | Setup and troubleshooting for the prek/pre-commit lint gate. |
| [self-rationalization-guard](src/claude_all/skills/generic/self-rationalization-guard/SKILL.md) | Catches Claude stalling or avoiding a task and redirects it to act. |
| [subagent-prompting](src/claude_all/skills/generic/subagent-prompting/SKILL.md) | Checklist for writing prompts for subagents. |
| [agent-orchestration](src/claude_all/skills/generic/agent-orchestration/SKILL.md) | Running many subagents at once — what breaks and how to dispatch around it. |
| [verification-loop](src/claude_all/skills/generic/verification-loop/SKILL.md) | Six-gate pre-PR checklist: lint, types, tests, coverage, security, diff. |
| [architecture-decision-guard](src/claude_all/skills/generic/architecture-decision-guard/SKILL.md) | Don't add a new layer or abstraction without a real need. |
| [regression-gates](src/claude_all/skills/generic/regression-gates/SKILL.md) | Add a new lint rule to an old codebase without breaking every commit. |
| [mock-drift-sweep](src/claude_all/skills/generic/mock-drift-sweep/SKILL.md) | Update every mock after a function's signature changes. |
| [i18n-management](src/claude_all/skills/generic/i18n-management/SKILL.md) | Add a translation key and audit for locale drift across every i18n system. |
| [execution-trace-audit](src/claude_all/skills/generic/execution-trace-audit/SKILL.md) | Trace a service's entrypoints to find dead code and bugs. |
| [diff-retrospective](src/claude_all/skills/generic/diff-retrospective/SKILL.md) | Turn recently merged PRs into new guardrails. |
| [research-before-build](src/claude_all/skills/generic/research-before-build/SKILL.md) | Check nothing like this already exists before building it. |
| [security-audit](src/claude_all/skills/generic/security-audit/SKILL.md) | Whole-stack security review — app, secrets, dependencies, CI/CD, cloud. |
| [hook-authoring](src/claude_all/skills/generic/claude-hooks/SKILL.md) | How to write and debug Claude Code hooks. |
| [wait-for-ready](src/claude_all/skills/generic/wait-for-ready/SKILL.md) | Poll until a service is ready instead of a fixed sleep. |
| [humanink](src/claude_all/skills/generic/humanink/SKILL.md) | Detects AI-sounding writing and rewrites it to sound human. |
| [repo-audit](src/claude_all/skills/generic/repo-audit/SKILL.md) | Full repo quality scorecard and improvement roadmap. |
| [session-harvest](src/claude_all/skills/generic/session-harvest/SKILL.md) | Mines your Claude Code history for what to automate next. |
| [done](src/claude_all/skills/generic/done/SKILL.md) | `/done` — lint, test, and commit. No review, no PR. |
| [merge-main](src/claude_all/skills/generic/merge-main/SKILL.md) | `/merge-main` — merges `origin/main` in and resolves real conflicts, not just text ones. |
| [done-pr](src/claude_all/skills/generic/done-pr/SKILL.md) | `/done-pr` — lint, test, review, docs, then opens the PR. |
| [resource-scaffolder](src/claude_all/skills/generic/resource-scaffolder/SKILL.md) | Turns an approved idea into a real skill, agent, or hook. |
| [implement-loop](src/claude_all/skills/generic/implement-loop/SKILL.md) | `/implement-loop` — implements an approved backlog one story at a time. |
| [retro](src/claude_all/skills/generic/retro/SKILL.md) | `/retro` — turns recent history and code into a prioritized backlog of fixes. |
| [requirements-ears](src/claude_all/skills/generic/requirements-ears/SKILL.md) | Turns a feature idea into precise, testable requirements. |

## Hooks

Scripts Claude Code runs automatically around tool calls — mostly quiet reminders, a few hard blocks.

| Hook | Event | What it does |
| --- | --- | --- |
| [`config-protection.py`](src/claude_all/hooks/config-protection.py) | PreToolUse (Claude only) | Asks before editing lint config or hook settings. |
| [`worktree-isolation-guard.py`](src/claude_all/hooks/worktree-isolation-guard.py) | PreToolUse (Claude only) | Asks before editing files directly on `main`. |
| [`mock-spec-guard.py`](src/claude_all/hooks/mock-spec-guard.py) | PreToolUse | Reminds you to spec a mock instead of leaving it bare. |
| [`test-data-isolation-guard.py`](src/claude_all/hooks/test-data-isolation-guard.py) | PreToolUse | Reminds you not to hardcode tenant IDs in tests. |
| [`python-orjson-guard.py`](src/claude_all/hooks/python-orjson-guard.py) | PreToolUse | Blocks stdlib `json` in favor of `orjson`. |
| [`python-structlog-guard.py`](src/claude_all/hooks/python-structlog-guard.py) | PreToolUse | Blocks stdlib `logging` in favor of `structlog`. |
| [`python-settings-env-guard.py`](src/claude_all/hooks/python-settings-env-guard.py) | PreToolUse | Blocks raw `os.environ` reads in favor of typed settings. |
| [`python-thread-subprocess-guard.py`](src/claude_all/hooks/python-thread-subprocess-guard.py) | PreToolUse | Blocks raw threads/subprocess in favor of the project's wrappers. |
| [`lockfile-protection.py`](src/claude_all/hooks/lockfile-protection.py) | PreToolUse | Blocks direct edits to package-manager lockfiles. |
| [`junk-drawer-guard.py`](src/claude_all/hooks/junk-drawer-guard.py) | PreToolUse | Blocks creating a new `utils.py`/`helpers.py`-style junk-drawer module. |
| [`destructive-command-guard.py`](src/claude_all/hooks/destructive-command-guard.py) | PreToolUse | Blocks catastrophic commands — `rm -rf /`, force pushes, `DROP TABLE`. |
| [`secret-leak-guard.py`](src/claude_all/hooks/secret-leak-guard.py) | PreToolUse | Blocks a commit that would leak a credential. |
| [`supply-chain-guard.py`](src/claude_all/hooks/supply-chain-guard.py) | PreToolUse | Flags risky package installs before they run. |
| [`uv-run-guard.py`](src/claude_all/hooks/uv-run-guard.py) | PreToolUse | In a uv project, blocks running a `.venv` tool outside `uv run` (`pytest`, `.venv/bin/ruff`, `uvx mypy`, `python -m pytest`), a bare `python`/`python3`, and `pgrep -f`. |
| [`edited-files-accumulator.py`](src/claude_all/hooks/edited-files-accumulator.py) | PostToolUse | Tracks which files changed this turn. |
| [`prek-stop-runner.py`](src/claude_all/hooks/prek-stop-runner.py) | Stop | Runs prek once per response instead of once per edit. |
| [`suggest-compact.py`](src/claude_all/hooks/suggest-compact.py) | PreToolUse | Reminds you to run `/compact` when context is getting full. |
| [`python-style-skill-loader.py`](src/claude_all/hooks/python-style-skill-loader.py) | SessionStart | Reminds Claude to load the Python style skill in a Python repo. |
| [`frontend-style-skill-loader.py`](src/claude_all/hooks/frontend-style-skill-loader.py) | SessionStart | Reminds Claude to load the frontend style skill in a repo that uses React, Vue or another frontend framework. |
| [`worktree-count-nudge.py`](src/claude_all/hooks/worktree-count-nudge.py) | SessionStart | Nudges cleanup once the git worktree count passes a threshold. |

## Plugins

A plugin is a third-party tool installed via `claude plugin install` (Claude Code marketplace) or `pipx` (a plain pip package). Each lives at `src/claude_all/plugins/<name>/plugin.json` with a `type` field of `claude-marketplace` or `pip`. A `claude-marketplace` plugin installs into Codex from the same marketplace (unless it sets `"codex": false`), and replaces the MCP server of the same name that an older `claude-all` registered. These come only with the CLI, not with this repo's own marketplace.

| Plugin | What it's for |
| --- | --- |
| [`context7`](src/claude_all/plugins/context7/plugin.json) | Fresh library docs on demand. Sign in once per host; no API key. |
| [`pg-aiguide`](src/claude_all/plugins/pg-aiguide/plugin.json) | Postgres skills (table design, migrations, search, TimescaleDB) and documentation search. Claude Code only: Codex rejects the plugin. |
| [`playwright`](src/claude_all/plugins/playwright/plugin.json) | Browser automation — navigate, click, fill, screenshot. |
| [`postgres`](src/claude_all/plugins/postgres/plugin.json) | Query and inspect any Postgres database through [`microsoft/postgres-mcp`](https://github.com/microsoft/postgres-mcp), plus best-practice skills. Add a read-only connection after install; it can write if the connection allows it. |
| [`terraform`](src/claude_all/plugins/terraform/plugin.json) | Terraform Registry lookups, provider docs, module discovery. Needs Docker. |

## MCPs

MCP servers with no published plugin. Each lives at
`src/claude_all/mcps/<name>/mcp.json` and installs through the selected host CLI.

| MCP | What it's for |
| --- | --- |
| [`code-review-graph`](src/claude_all/mcps/code-review-graph/mcp.json) | Codebase knowledge graph — risk-scored diff review, hub/bridge detection, surprise-scoring, knowledge gaps, dead code. Run `code-review-graph build` in each target repo after install. |

**Secrets:** an MCP config value prefixed `keychain:NAME` is resolved from the macOS
keychain by a runtime shell launcher in both hosts — nothing is ever stored in
plaintext. The installer prints the required setup message after installation. Store
one once:

```bash
security add-generic-password -U -a "$USER" -s "NAME" -w   # prompts for the value
```

Re-run the same command with a new value to rotate it — no MCP re-install needed.

## Tools

CLI tools installed at the OS level, not into `~/.claude/`. Each lives at `src/claude_all/tools/<name>/tool.json`.

| Tool | What it's for |
| --- | --- |
| [`rtk`](src/claude_all/tools/rtk/tool.json) | Cuts token cost on common CLI output (git, grep, aws, pytest, …) by 60-90%. |
| [`code-review-graph`](src/claude_all/tools/code-review-graph/tool.json) | A code knowledge graph for faster, cheaper code review. |
| [`worktrunk`](src/claude_all/tools/worktrunk/tool.json) | `wt` — one-command task worktrees for parallel agents; prints the shell-integration and Claude/Codex plugin steps to run. |

## Instructions

Standalone rules injected into `~/.claude/CLAUDE.md` — no agent or skill attached, just a rule.

| Instruction | What it does |
| --- | --- |
| [`delegate-search`](src/claude_all/instructions/delegate-search/claude_md.md) | Routes broad codebase search to the `Explore` agent instead of grep loops. |
| [`agent-era-rules`](src/claude_all/instructions/agent-era-rules/claude_md.md) | Standing rules learned from running AI agents on a real codebase. |
| [`tool-dispatch`](src/claude_all/instructions/tool-dispatch/claude_md.md) | Prefer built-in tools and agents over raw bash for common commands. |
| [`bash-safety`](src/claude_all/instructions/bash-safety/claude_md.md) | Avoid credential leaks and destructive writes in shell commands. |
| [`response-style`](src/claude_all/instructions/response-style/claude_md.md) | Keep replies short and checkpointed. |
| [`worktree-isolation`](src/claude_all/instructions/worktree-isolation/claude_md.md) | Branch before editing a shared repo; never wipe another session's work. |
| [`secrets-in-shell`](src/claude_all/instructions/secrets-in-shell/claude_md.md) | Fetch secrets at point of use; never print them to the transcript. |
| [`commit-cadence`](src/claude_all/instructions/commit-cadence/claude_md.md) | Commit early and often, WIP commits included. |

## Model strategy

- **Haiku** (`claude-haiku-5-5`) — mechanical work: read, run, report.
- **Sonnet** (`claude-sonnet-5-5`) — judgment work: review, refactor, debug.
- **Opus** (`claude-opus-5-5`) — reserved for the main session, not delegated to agents.
- **Fable** (`claude-fable-5-2`) — not used by any shipped agent; costs more than Opus, so opt in per agent only when you need it.

## Contributing back

Found something reusable in your own project — a skill, agent, or hook that isn't project-specific? Open a PR:

1. Add it under the right category in `src/claude_all/agents/`, `skills/`, `hooks/`, or `instructions/` (see `CLAUDE.md`).
2. Strip project-specific names — use the placeholders in `CLAUDE.md` (`myapp`, `acme`, `example.com`, …).
3. Run `prek run --all-files`.
4. Open a PR at <https://github.com/brunofaust/claude-all>.
