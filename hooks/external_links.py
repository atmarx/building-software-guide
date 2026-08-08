"""Mark external links so they open outward, safely and visibly.

Runs at build time on each page's rendered content.  Any anchor pointing off
this site gets:

    target="_blank"                  opens in a new tab
    rel="noopener noreferrer"        severs window.opener and referrer leakage
    class="external"                 CSS hangs the diagonal-arrow indicator here

Internal links, in-page anchors, mailto:, and relative paths are left alone.
Anchors wrapping an image get the target/rel treatment but not the arrow —
a glyph welded to the corner of a screenshot looks like a rendering bug.

Registered via `hooks:` in mkdocs.yml.  Build-time rather than JavaScript so
the behavior is baked into the HTML: it survives with JS disabled, it can't
flash unstyled, and it shows up correctly in the search index.
"""

import re
from urllib.parse import urlparse

# Opening tag plus its contents, non-greedy.  Python-Markdown emits
# well-formed, non-nested anchors, so this is safe here.
ANCHOR = re.compile(r"<a\b([^>]*)>(.*?)</a>", re.IGNORECASE | re.DOTALL)
HREF = re.compile(r"""href\s*=\s*["']([^"']*)["']""", re.IGNORECASE)
CLASS = re.compile(r"""(class\s*=\s*["'])([^"']*)(["'])""", re.IGNORECASE)
HAS_TARGET = re.compile(r"\btarget\s*=", re.IGNORECASE)
HAS_REL = re.compile(r"\brel\s*=", re.IGNORECASE)

REL_VALUE = "noopener noreferrer"


def _is_external(href: str, site_host: str) -> bool:
    """True when href leaves this site."""
    if not href:
        return False

    # Fragments, relative paths, and non-web schemes stay put.
    if href.startswith(("#", "/", ".", "?")):
        return False

    parsed = urlparse(href)
    if parsed.scheme not in ("http", "https"):
        return False  # mailto:, tel:, etc.
    if not parsed.netloc:
        return False

    # Protocol-relative and absolute links back to ourselves are internal.
    host = parsed.netloc.lower().removeprefix("www.")
    return host != site_host


def _add_class(attrs: str, new_class: str) -> str:
    """Append a class, preserving any that are already there."""
    if CLASS.search(attrs):
        return CLASS.sub(
            lambda m: f"{m.group(1)}{m.group(2)} {new_class}{m.group(3)}", attrs, count=1
        )
    return f'{attrs.rstrip()} class="{new_class}"'


def on_page_content(html, page, config, files, **kwargs):
    site_url = config.get("site_url") or ""
    site_host = urlparse(site_url).netloc.lower().removeprefix("www.")

    def rewrite(match: re.Match) -> str:
        attrs, inner = match.group(1), match.group(2)

        href_match = HREF.search(attrs)
        if not href_match or not _is_external(href_match.group(1), site_host):
            return match.group(0)

        # Respect an explicit target the author already set.
        if not HAS_TARGET.search(attrs):
            attrs = f'{attrs.rstrip()} target="_blank"'
        if not HAS_REL.search(attrs):
            attrs = f'{attrs.rstrip()} rel="{REL_VALUE}"'

        # Arrow only on textual links — not on image or icon links.
        if "<img" not in inner.lower() and "<svg" not in inner.lower():
            attrs = _add_class(attrs, "external")

        return f"<a{attrs}>{inner}</a>"

    return ANCHOR.sub(rewrite, html)
