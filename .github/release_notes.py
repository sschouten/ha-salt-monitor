"""Print the CHANGELOG section of one version, for the release notes."""

import sys


def notes(version: str, changelog: str) -> str:
    lines: list[str] = []
    inside = False
    for line in changelog.splitlines():
        if line.startswith("## "):
            if inside:
                break
            inside = line[3:].strip() == version
            continue
        if inside:
            lines.append(line)
    return "\n".join(lines).strip() or f"Version {version}."


if __name__ == "__main__":
    print(notes(sys.argv[1], open("CHANGELOG.md", encoding="utf-8").read()))
