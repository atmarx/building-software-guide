#!/usr/bin/env python3
"""Audit the internal link graph of an MkDocs site.

The premise: for a book-shaped site, the matrix of links *is* the corpus in
action.  Cross-references aren't decoration or navigational polish — they're
the argument structure, externalized.  A page nothing links to isn't merely
under-cross-referenced; it isn't participating in any argument the book makes.

That reframing is what makes this worth running.  Link gaps are where
contradictions hide: this guide once recommended provenance verification
without qualification on one page while a case study on another documented
provenance holding perfectly as malware shipped.  Two pages disagreeing inside
one book, surviving because no link connected them.  No amount of proofreading
finds that.  The graph does.

Three checks:

  broken    a link whose target file — or #anchor — doesn't exist
  orphans   a page with no inbound link from anywhere else in the book
  weak      a page cited only from an index, i.e. reachable but not argued from

Stdlib only, no MkDocs import, nothing to install.  Point it at any MkDocs
repo:

    python3 scripts/link-audit.py
    python3 scripts/link-audit.py --docs ../other-book/docs
    python3 scripts/link-audit.py --corpus concepts security practices
    python3 scripts/link-audit.py --strict        # exit 1 on any finding
    python3 scripts/link-audit.py --json          # machine-readable

Anchor checking replicates Python-Markdown's toc slugifier, including
`{#explicit-id}` overrides from attr_list.  It's accurate for ordinary
headings and best-effort for exotic ones — a reported anchor miss is worth
a look, not an automatic failure.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

# --------------------------------------------------------------------------
# Markdown parsing
# --------------------------------------------------------------------------

# Inline links: [text](target).  Skips images (![...]) via the negative
# lookbehind, and skips <...> autolinks, which are always absolute here.
LINK = re.compile(r"(?<!!)\[(?:[^\]]*)\]\(\s*([^)\s]+)(?:\s+\"[^\"]*\")?\s*\)")

# Reference-style definitions: [label]: target
# The (?!\^) is load-bearing — without it this swallows footnote definitions
# ([^wiz]: Wiz Research. "keyv ...") and reports their first word as a broken
# link target.  Ask how I know.
REF_DEF = re.compile(r"^\s{0,3}\[(?!\^)[^\]]+\]:\s*(\S+)", re.MULTILINE)

# ATX headings, with optional {#explicit-id} from attr_list.
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)
EXPLICIT_ID = re.compile(r"\{#([^}\s]+)[^}]*\}\s*$")

# Fenced code blocks — links inside them are examples, not references.
FENCE = re.compile(r"^(?P<f>```+|~~~+).*?^(?P=f)\s*$", re.MULTILINE | re.DOTALL)

# Inline formatting to strip before slugifying a heading.
INLINE_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
INLINE_MARKS = re.compile(r"[`*_~]|:[a-z0-9_+-]+:|\{[^}]*\}")

SCHEMES = ("http://", "https://", "mailto:", "tel:", "ftp://", "data:", "//")


def strip_code(text: str) -> str:
    """Blank out fenced blocks, preserving line numbers for reporting."""
    return FENCE.sub(lambda m: "\n" * m.group(0).count("\n"), text)


def slugify(text: str) -> str:
    """Match markdown.extensions.toc.slugify (separator='-', unicode=False)."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^\w\s-]", "", text).strip().lower()
    return re.sub(r"[-\s]+", "-", text)


def heading_anchors(text: str) -> set[str]:
    """Every #anchor a page exposes.

    Python-Markdown de-duplicates repeated slugs by appending _1, _2, ... so a
    page with two "## Notes" yields `notes` and `notes_1`.
    """
    anchors: set[str] = set()
    for _, raw in HEADING.findall(strip_code(text)):
        explicit = EXPLICIT_ID.search(raw)
        if explicit:
            anchors.add(explicit.group(1))
            continue
        clean = INLINE_MARKS.sub("", INLINE_LINK.sub(r"\1", raw))
        slug = slugify(clean)
        if not slug:
            continue
        if slug not in anchors:
            anchors.add(slug)
        else:
            n = 1
            while f"{slug}_{n}" in anchors:
                n += 1
            anchors.add(f"{slug}_{n}")
    return anchors


def outbound_links(text: str) -> list[tuple[int, str]]:
    """(line number, target) for every internal link on the page."""
    stripped = strip_code(text)
    found: list[tuple[int, str]] = []
    for pattern in (LINK, REF_DEF):
        for m in pattern.finditer(stripped):
            target = m.group(1).strip("<>")
            if not target or target.startswith(SCHEMES) or ":" in target.split("/")[0]:
                continue
            found.append((stripped.count("\n", 0, m.start()) + 1, target))
    return found


# --------------------------------------------------------------------------
# Graph
# --------------------------------------------------------------------------


def build_graph(docs: Path):
    """Return (pages, anchors, inbound, broken).

    `pages` are docs-relative POSIX paths.  `inbound[target]` maps to the set
    of pages linking at it.  Self-links don't count — a page can't argue from
    itself.
    """
    pages = sorted(
        p.relative_to(docs).as_posix() for p in docs.rglob("*.md") if p.is_file()
    )
    page_set = set(pages)

    anchors: dict[str, set[str]] = {}
    sources: dict[str, str] = {}
    for rel in pages:
        text = (docs / rel).read_text(encoding="utf-8", errors="replace")
        sources[rel] = text
        anchors[rel] = heading_anchors(text)

    inbound: dict[str, set[str]] = defaultdict(set)
    broken: list[dict] = []

    for rel in pages:
        here = Path(rel).parent
        for line, target in outbound_links(sources[rel]):
            path_part, _, anchor = target.partition("#")

            # Pure in-page anchor: validate against this page's own headings.
            if not path_part:
                if anchor and anchor not in anchors[rel]:
                    broken.append(
                        {"page": rel, "line": line, "target": target,
                         "reason": "anchor not found on this page"}
                    )
                continue

            if path_part.startswith("/"):
                resolved = path_part.lstrip("/")
            else:
                resolved = (here / path_part).as_posix()
            resolved = Path(resolved).as_posix()
            # Normalize ../ segments without touching the filesystem.
            parts: list[str] = []
            for seg in resolved.split("/"):
                if seg in ("", "."):
                    continue
                if seg == "..":
                    if parts:
                        parts.pop()
                    continue
                parts.append(seg)
            resolved = "/".join(parts)

            # Directory-style link to a section index.
            candidates = [resolved]
            if not resolved.endswith(".md"):
                candidates += [f"{resolved}.md", f"{resolved}/index.md"]

            hit = next((c for c in candidates if c in page_set), None)
            if hit is None:
                # Non-markdown assets (images, downloads) are fine if present.
                if (docs / resolved).exists():
                    continue
                broken.append(
                    {"page": rel, "line": line, "target": target,
                     "reason": "target not found"}
                )
                continue

            if anchor and anchor not in anchors[hit]:
                broken.append(
                    {"page": rel, "line": line, "target": target,
                     "reason": f"anchor not found in {hit}"}
                )

            if hit != rel:
                inbound[hit].add(rel)

    return pages, anchors, inbound, broken


def is_index(page: str) -> bool:
    return Path(page).name == "index.md"


def audit(docs: Path, corpus: list[str] | None, targets: list[str] | None,
          ignore: list[str]):
    pages, _, inbound, broken = build_graph(docs)

    def skip(page: str) -> bool:
        return any(Path(page).match(pat) or page.startswith(pat.rstrip("*/") + "/")
                   for pat in ignore)

    orphans, weak, rows = [], [], []
    for page in pages:
        if is_index(page) or skip(page):
            continue  # section indexes are entered from nav, not cited
        if targets and page.split("/")[0] not in targets:
            continue
        refs = inbound.get(page, set())
        substantive = {r for r in refs if not is_index(r)}

        if corpus:
            in_corpus = {r for r in refs if r.split("/")[0] in corpus}
            if not in_corpus:
                orphans.append(page)
            elif not {r for r in in_corpus if not is_index(r)}:
                weak.append(page)
        else:
            if not refs:
                orphans.append(page)
            elif not substantive:
                weak.append(page)

        rows.append((len(refs), len(substantive), page))

    rows.sort(key=lambda r: (-r[0], r[2]))
    return {
        "docs": str(docs),
        "corpus": corpus or [],
        "targets": targets or [],
        "pages": len(pages),
        "links": sum(len(v) for v in inbound.values()),
        "broken": broken,
        "orphans": orphans,
        "weak": weak,
        "distribution": [
            {"page": p, "inbound": n, "substantive": s} for n, s, p in rows
        ],
    }


# --------------------------------------------------------------------------
# Reporting
# --------------------------------------------------------------------------

BOLD, DIM, RED, YEL, GRN, OFF = (
    ("\033[1m", "\033[2m", "\033[31m", "\033[33m", "\033[32m", "\033[0m")
    if sys.stdout.isatty()
    else ("", "", "", "", "", "")
)


def report(res: dict, show_all: bool) -> None:
    print(f"\n{BOLD}Link audit — {res['docs']}{OFF}")
    cited_by = ", ".join(res["corpus"]) if res["corpus"] else "anywhere"
    checking = ", ".join(res["targets"]) if res["targets"] else "every page"
    print(f"{DIM}{res['pages']} pages · {res['links']} inbound edges · "
          f"checking {checking}, cited from {cited_by}{OFF}\n")

    if res["broken"]:
        print(f"{RED}{BOLD}BROKEN LINKS ({len(res['broken'])}){OFF}")
        for b in res["broken"]:
            print(f"  {b['page']}:{b['line']}  {BOLD}{b['target']}{OFF}  {DIM}— {b['reason']}{OFF}")
        print()

    if res["orphans"]:
        label = "no inbound link from the corpus" if res["corpus"] else "no inbound link from anywhere"
        print(f"{RED}{BOLD}ORPHANS ({len(res['orphans'])}){OFF} {DIM}— {label}{OFF}")
        for p in res["orphans"]:
            print(f"  {p}")
        print()

    if res["weak"]:
        print(f"{YEL}{BOLD}WEAK ({len(res['weak'])}){OFF} {DIM}— cited only from an index; listed, not argued from{OFF}")
        for p in res["weak"]:
            print(f"  {p}")
        print()

    dist = res["distribution"]
    if show_all:
        print(f"{BOLD}INBOUND DISTRIBUTION{OFF} {DIM}(total / from non-index pages){OFF}")
        for row in dist:
            print(f"  {row['inbound']:>3} / {row['substantive']:<3}  {row['page']}")
        print()

    if not (res["broken"] or res["orphans"] or res["weak"]):
        print(f"{GRN}Clean — every page is linked, and every link resolves.{OFF}\n")
    elif not show_all and dist:
        best = dist[0]
        print(f"{DIM}Best-connected: {best['page']} ({best['inbound']} inbound). "
              f"Run with --all for the full distribution.{OFF}\n")


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Audit the internal link graph of an MkDocs site.",
        epilog="The matrix of links is the corpus in action.",
    )
    ap.add_argument("--docs", default=None,
                    help="docs directory (default: ./docs relative to repo root)")
    ap.add_argument("--corpus", nargs="+", metavar="DIR", default=None,
                    help="top-level dirs that count as the teaching corpus; a page "
                         "not cited from one of these is an orphan even if other "
                         "pages link it")
    ap.add_argument("--targets", nargs="+", metavar="DIR", default=None,
                    help="only audit pages in these dirs (e.g. --targets lessons-learned "
                         "to ask 'is every case study argued from somewhere?')")
    ap.add_argument("--ignore", nargs="+", metavar="GLOB", default=["includes/*"],
                    help="paths never expected to be linked (default: includes/*, "
                         "which holds snippets auto-appended at build time)")
    ap.add_argument("--all", action="store_true", help="print the full inbound distribution")
    ap.add_argument("--json", action="store_true", help="emit JSON instead of a report")
    ap.add_argument("--strict", action="store_true",
                    help="exit 1 on any finding (for CI); default exits 1 only on broken links")
    args = ap.parse_args()

    docs = Path(args.docs) if args.docs else Path(__file__).resolve().parent.parent / "docs"
    if not docs.is_dir():
        print(f"error: no docs directory at {docs}", file=sys.stderr)
        return 2

    res = audit(docs, args.corpus, args.targets, args.ignore)

    if args.json:
        json.dump(res, sys.stdout, indent=2)
        print()
    else:
        report(res, args.all)

    if res["broken"]:
        return 1
    if args.strict and (res["orphans"] or res["weak"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
