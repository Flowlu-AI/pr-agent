# PR Agent design notes

> Rewrite this file in your own words once you understand each decision. The questions below are the ones an interviewer is likely to ask.

## What it does
Reviews every pull request automatically and posts one comment with structured findings.

## Allowed actions
| Action | Can touch | Can't touch |
|---|---|---|
| `read_diff` | The PR's changed lines | Anything outside the PR |
| `read_file` | Files inside the repo | `.env`, keys, credentials, `.git/`, workflow files, anything outside the repo |
| `post_comment` | One comment on the PR (updated in place) | Merging, approving, pushing, deleting |

Anything not on this list raises `GuardError` and is logged.

## Key decisions to be able to explain
1. Why validate with a schema instead of posting the model's text directly?
2. Why fail closed instead of posting a partial review?
3. Why redact secrets before the LLM call rather than after?
4. Why use `pull_request` instead of `pull_request_target`?
5. Why drop findings that point at lines not in the diff?
6. How would you measure whether the reviewer is any good?
