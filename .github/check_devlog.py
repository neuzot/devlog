"""Check the tracked Obsidian vault from the repository root."""
import re
import subprocess
import sys
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml
from markdown_it import MarkdownIt

root = Path.cwd()
files = {Path(p) for p in subprocess.check_output(
    ["git", "ls-files", "-z"], text=True
).split("\0") if p}
notes = {p for p in files if p.suffix == ".md" and p.parts[0] in {"daily", "adr"}}
notes.add(Path("roadmap.md"))
parser = MarkdownIt()


def metadata(path, data):
    if not isinstance(data, dict):
        raise ValueError("expected YAML front matter")
    kind = "roadmap" if path.name == "roadmap.md" else path.parts[0]
    if data.get("type") != kind:
        yield f"expected type {kind}"
    day = date.fromisoformat(str(data.get("date")))
    if kind == "daily" and not path.name.startswith(f"{day}-"):
        yield "filename and date disagree"
    if kind == "adr" and not path.name.startswith(f"{data.get('id')}-"):
        yield "filename and ADR id disagree"
    if not isinstance(data.get("summary"), str) or not data["summary"].strip():
        yield "missing summary"
    if not isinstance(data.get("tags"), list) or not data["tags"]:
        yield "expected a nonempty tags list"


def check(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError("missing YAML front matter delimiters")
    end = lines.index("---", 1)
    yield from metadata(path, yaml.safe_load("\n".join(lines[1:end])))
    tokens = parser.parse("\n".join(lines[end + 1:]))
    if not any(t.type == "heading_open" and t.tag == "h1" for t in tokens):
        yield "missing H1 title"
    for block in tokens:
        for token in block.children or []:
            if token.type in {"link_open", "image"}:
                url = urlsplit(token.attrGet("href" if token.type == "link_open" else "src"))
                if url.scheme or url.netloc or not url.path:
                    continue
                target = unquote(url.path)
                base = root if target.startswith("/") else root / path.parent
                dest = (base / target.lstrip("/")).resolve()
                if not dest.is_relative_to(root) or dest.relative_to(root) not in files or not dest.is_file():
                    yield f"missing local file {target}"
            elif token.type == "text":
                for link in re.findall(r"\[\[([^\]]+)\]\]", token.content):
                    name = link.split("|")[0].split("#")[0].strip()
                    if not name:
                        continue
                    candidates = {name, name + ".md"}
                    if not any(
                        (p.name in candidates or str(p) in candidates
                         or p in {path.parent / c for c in candidates})
                        and p.is_file() for p in files
                    ):
                        yield f"missing wiki target {name}"


errors = 0
for path in sorted(notes):
    try:
        for message in check(path):
            print(f"{path}: {message}", file=sys.stderr)
            errors += 1
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"{path}: {exc}", file=sys.stderr)
        errors += 1
print(f"Checked {len(notes)} documents, found {errors} errors.")
sys.exit(bool(errors))
