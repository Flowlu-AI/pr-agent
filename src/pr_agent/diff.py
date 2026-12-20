"""Parse a unified diff into the files and line numbers a reviewer may comment on."""

import re
from dataclasses import dataclass, field

HUNK_HEADER = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


@dataclass
class ChangedFile:
    path: str
    added_lines: dict[int, str] = field(default_factory=dict)  # new line number -> text


def parse_diff(diff_text: str) -> list[ChangedFile]:
    files: list[ChangedFile] = []
    current: ChangedFile | None = None
    new_line = 0

    for raw in diff_text.splitlines():
        if raw.startswith("+++ "):
            path = raw[4:].strip()
            if path == "/dev/null":  # file deleted: nothing to comment on
                current = None
                continue
            if path.startswith("b/"):
                path = path[2:]
            current = ChangedFile(path=path)
            files.append(current)
            continue
        if raw.startswith("--- ") or raw.startswith("diff --git"):
            continue
        match = HUNK_HEADER.match(raw)
        if match:
            new_line = int(match.group(1))
            continue
        if current is None:
            continue
        if raw.startswith("+"):
            current.added_lines[new_line] = raw[1:]
            new_line += 1
        elif raw.startswith("-"):
            continue  # removed lines don't exist in the new file
        elif raw.startswith("\\"):
            continue  # "\ No newline at end of file"
        else:
            new_line += 1  # context line
    return files


def commentable_lines(files: list[ChangedFile]) -> dict[str, set[int]]:
    return {f.path: set(f.added_lines) for f in files}
