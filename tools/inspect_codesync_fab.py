#!/usr/bin/env python3
from pathlib import Path
import re

matches = [
    p for root in Path("work/codesync").glob("smali*")
    if (p := root / "org" / "rbmain" / "ui" / "DialogsActivity.smali").is_file()
]
if len(matches) != 1:
    raise SystemExit(f"Expected one DialogsActivity.smali, found {len(matches)}")

lines = matches[0].read_text(encoding="utf-8").splitlines()
method_start = re.compile(r"^\\.method\\b")
keys = re.compile(r"FloatingActionButton|floatingButton|bottomMargin|setLayoutParams|setTranslationY|setY\\(|addView\\(")
print("=== DialogsActivity FAB layout diagnostics ===")
print(f"File lines: {len(lines)}")
i = 0
while i < len(lines):
    if not method_start.search(lines[i]):
        i += 1
        continue
    start = i
    while i < len(lines) and not lines[i].startswith(".end method"):
        i += 1
    end = min(i + 1, len(lines))
    body = lines[start:end]
    positions = [j for j, line in enumerate(body) if keys.search(line)]
    if positions:
        print("\\n--- " + body[0] + " ---")
        intervals = []
        for pos in positions:
            left, right = max(0, pos - 8), min(len(body), pos + 13)
            if intervals and left <= intervals[-1][1]:
                intervals[-1] = (intervals[-1][0], max(intervals[-1][1], right))
            else:
                intervals.append((left, right))
        for left, right in intervals:
            for j in range(left, right):
                print(f"{start + j + 1}: {body[j]}")
            print("...")
    i += 1
print("=== End diagnostics ===")
