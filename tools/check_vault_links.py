#!/usr/bin/env python3
"""Check the Obsidian vault in docs/ for broken links and duplicate note names.

Run from the repository root:  python3 tools/check_vault_links.py
Exit code 1 if anything is wrong.
"""
import pathlib
import re
import sys
from collections import defaultdict

VAULT = pathlib.Path(__file__).resolve().parent.parent / "docs"
LINK = re.compile(r"!?\[\[([^\]\[]+?)\]\]")


def norm(heading):
    """Compare headings the loose way Obsidian does: ignore case, links and punctuation."""
    heading = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", heading)
    return re.sub(r"[^a-z0-9]+", "", heading.lower())


def strip_code(text):
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    return re.sub(r"`[^`\n]*`", "", text)


files = [p for p in VAULT.rglob("*") if p.is_file() and ".obsidian" not in p.parts and ".trash" not in p.parts]
notes = [p for p in files if p.suffix == ".md"]
by_name = defaultdict(list)
for p in files:
    by_name[p.stem if p.suffix == ".md" else p.name].append(p)

problems = []
for name, paths in sorted(by_name.items()):
    if len(paths) > 1:
        problems.append(f"duplicate name '{name}': " + ", ".join(str(p.relative_to(VAULT)) for p in paths))

headings, blocks = {}, {}
for p in notes:
    text = p.read_text(encoding="utf-8")
    headings[p] = {norm(m.group(1)) for m in re.finditer(r"^#{1,6}\s+(.*?)\s*$", text, flags=re.M)}
    blocks[p] = set(re.findall(r"\^([A-Za-z0-9-]+)\s*$", text, flags=re.M))

for p in notes:
    rel = p.relative_to(VAULT)
    text = strip_code(p.read_text(encoding="utf-8"))
    for m in LINK.finditer(text):
        target = re.split(r"\\?\|", m.group(1), maxsplit=1)[0].strip()
        name, _, anchor = target.partition("#")
        name = name.strip()
        if name:
            key = name.split("/")[-1]
            key = key[:-3] if key.endswith(".md") else key
            found = by_name.get(key)
            if not found:
                problems.append(f"{rel}: no note called '{name}'")
                continue
            dest = found[0]
        else:
            dest = p
        if not anchor or dest.suffix != ".md":
            continue
        if anchor.startswith("^"):
            if anchor[1:] not in blocks[dest]:
                problems.append(f"{rel}: no block '{anchor}' in '{dest.stem}'")
        elif norm(anchor.split("#")[-1]) not in headings[dest]:
            problems.append(f"{rel}: no heading '{anchor}' in '{dest.stem}'")

for line in problems:
    print(line)
print(f"{len(notes)} notes checked, {len(problems)} problem(s)")
sys.exit(1 if problems else 0)
