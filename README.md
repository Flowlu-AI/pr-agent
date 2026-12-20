# PR Agent

An AI code reviewer that runs as a GitHub Action. It runs free on GitHub Models by default, or on Claude or OpenAI with your own key. When a pull request is opened, PR Agent reads the changes, asks an LLM to review them, and posts one structured comment with bugs, security issues and suggestions.

The model is never trusted directly. Its output has to pass a strict schema, its findings have to point at lines that actually changed, and secrets are stripped out before anything is sent to it.

## How it works

```
Pull request opened
        │
        ▼
GitHub Action ──► fetch diff ──► guardrails ──► LLM ──► validate ──► filter ──► post comment
                                    │                      │           │
                       strip sensitive files     strict Pydantic   drop findings on
                       redact secrets            schema, retry     files/lines not
                       size limit                once, then fail   in the diff
                                                 closed
```

## Safety design

| Risk | What PR Agent does |
|---|---|
| Model returns malformed or unexpected output | Strict Pydantic schema (`extra="forbid"`). One retry with the validation errors, then it fails closed and posts nothing. |
| Model invents files or line numbers | Every finding is checked against the lines added in the diff. Anything else is dropped and logged. |
| Secrets in the pull request | API keys, tokens, private keys and passwords are redacted before the diff leaves the runner. Files like `.env` and `*.pem` are removed entirely. |
| Agent does something it shouldn't | An allow-list of actions: `read_diff`, `read_file`, `post_comment`. Anything else raises an error and is logged. It cannot merge, push, delete or run commands. |
| Prompt injection in the code under review | The system prompt treats the diff as data, and the schema limits what the model can say. |
| Malicious forks stealing the API key | The workflow uses `pull_request` (no secrets for forks) and skips PRs from forks. |
| Too much access | Workflow permissions are limited to reading code and writing one comment. |

Every decision is written to an audit log as one JSON line per event.

## Run it locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt pytest
cp .env.example .env             # then add a GitHub token with the models permission

PYTHONPATH=src python -m pr_agent --diff-file examples/sample.diff
```

On Windows PowerShell, set the path with `$env:PYTHONPATH="src"` first.

## Use it on a repository

1. Nothing to set up for the free default: the workflow uses GitHub Models with the built-in token (`models: read`).
   To use Claude or OpenAI instead, add `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` under **Settings → Secrets and variables → Actions**.
2. Keep `.github/workflows/pr-agent.yml` in the repo.
3. Open a pull request. PR Agent posts a review comment and updates the same comment on each new push.

## Tests

```bash
pytest -q
```

The tests use a fake model, so they run without an API key. They cover malformed output, invalid severities, unexpected fields, hallucinated files and lines, secret redaction, path traversal and blocked actions.

## Evaluation

`evals/` holds diffs with planted bugs and the findings expected for each. `python evals/run_evals.py` reports how many planted bugs the model catches and how many extra findings it adds.

## Project layout

```
src/pr_agent/
  schema.py    Pydantic models: the contract the LLM must follow
  diff.py      Parses a unified diff into commentable lines
  guard.py     Allow-list, secret redaction, safe file reads
  llm.py       Prompt and model clients (GitHub Models, Claude, OpenAI)
  review.py    The pipeline: sanitize, review, validate, filter, sort
  render.py    Markdown comment
  github.py    Fetch the PR diff, post or update the comment
  audit.py     JSON audit log
tests/         Unit tests with a fake model
evals/         Planted-bug cases and the evaluation script
```

## Roadmap

- Agent loop: let the model request extra context with `read_file`, through the same guard
- Inline comments on the exact lines, not just one summary comment
- Larger evaluation set and precision tracking over time
- Azure OpenAI support
