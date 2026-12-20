# PR agent

Reviews a GitHub pull request with Claude and saves the findings in `reviews/`.
It only reads from GitHub. It never comments, approves, or merges.

The pull request's description, diff, and the full text of up to 20 modified
files are sent to the Claude API. Only use it on code you are allowed to share.

## Install

In this folder, run:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Connect to Claude

This needs a Claude Console account, which is separate from claude.ai and billed
by usage. Use either option:

1. **Browser sign-in, no key to manage.** Install Anthropic's `ant` tool from
   https://github.com/anthropics/anthropic-cli/releases (there is a Windows zip),
   then run `ant auth login`. If Claude Code later warns that its own login is
   ending, run `/login` there first. Otherwise it can switch to this sign-in
   without asking, sending the conversation so far to your Console organization
   and billing it.
2. **API key.** Create one at https://platform.claude.com/keys/api-keys. In
   Windows, search for "Edit environment variables for your account" and add a
   variable named `ANTHROPIC_API_KEY`. Then open a new terminal.

Never put a key in these files or paste one into a chat.

## Private repositories

Add a `GITHUB_TOKEN` variable the same way. Use a fine-grained token limited to
the repositories you need, with read-only access to Contents and Pull requests.
Public repositories work without one, up to GitHub's hourly limit.

## Use

```powershell
.\.venv\Scripts\python.exe pr_agent.py https://github.com/owner/repo/pull/123
```

- `--dry-run` saves exactly what would be sent, without calling Claude.
- `--effort medium` costs less. The default is `high`.
