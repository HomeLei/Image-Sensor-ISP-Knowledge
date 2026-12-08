"""MkDocs hook: adapt GitHub-style Markdown links for the documentation site.

The Markdown files under docs/ are written to read well on GitHub. On the
site a few of their links need a different target. This hook changes them in
memory at build time; the source files are never modified.

1. The hand-written language bar at the top of each page
   ("**English** | [简体中文](../../zh-CN/...) | [한국어](...)") is dropped,
   because the site header has its own language switcher that opens the same
   chapter in the other language.
2. Links that leave docs/ (for example ../../../examples/...):
   - images and other files under the repository's assets/ folder are
     published with the site and linked locally;
   - everything else points to the file on GitHub.
"""

from __future__ import annotations

import os
import posixpath
import re

from mkdocs.structure.files import File

REPO_URL = "https://github.com/HomeLei/Image-Sensor-ISP-Knowledge"
BRANCH = "main"
LOCALES = ("en", "zh-CN", "ko-KR")
SHARED_ASSETS_DIR = "assets"  # repository folder with images shared by all languages

_LOCALE_ALT = "|".join(re.escape(l) for l in LOCALES)
# A link to the same document in another language folder.
_LANG_LINK = re.compile(r"\[[^\]]+\]\((?:\.\./)+(?:" + _LOCALE_ALT + r")/[^)]*\)")
# One item of the language bar: a link or the bold current language.
_LANG_ITEM = r"(?:\*\*[^*]+\*\*|\[[^\]]+\]\([^)]*\))"
_LANG_BAR = re.compile(r"^\s*" + _LANG_ITEM + r"(?:\s*\|\s*" + _LANG_ITEM + r")+\s*$")
# Markdown link / image targets and HTML src/href attributes.
_MD_TARGET = re.compile(r"(\]\()([^)\s]+)((?:\s+\"[^\"]*\")?\))")
_HTML_TARGET = re.compile(r"""((?:src|href)=["'])([^"']+)(["'])""")
_FENCE = re.compile(r"^\s*(```|~~~)")
# Mermaid front matter added to every diagram on the site.
MERMAID_CONFIG = ["---", "config:", "  flowchart:", "    useMaxWidth: false", "---"]
# A numbered list item whose link text already starts with the chapter number,
# e.g. "1. [01 Optics](01_Optics/README.md)".
_CHAPTER_ITEM = re.compile(r"^\d+\.\s+(\[\d{2}\s[^\]]*\]\([^)]*\).*)$")


def _unnumber_chapter_lists(lines):
    """Show chapter lists without the extra 1. 2. 3. list numbers.

    The chapter titles already carry their number ("01 Optics"), so the
    ordered-list numbers would repeat it. Such lists are wrapped in a
    <div class="chapter-list"> that the site CSS shows without markers.
    """
    out = []
    i = 0
    while i < len(lines):
        if _CHAPTER_ITEM.match(lines[i]):
            block = []
            while i < len(lines) and _CHAPTER_ITEM.match(lines[i]):
                block.append("- " + _CHAPTER_ITEM.match(lines[i]).group(1))
                i += 1
            out += ['<div class="chapter-list" markdown>', ""] + block + ["", "</div>"]
        else:
            out.append(lines[i])
            i += 1
    return out


def _repo_root(config) -> str:
    return os.path.dirname(os.path.abspath(config.config_file_path))


def _docs_rel(config) -> str:
    rel = os.path.relpath(os.path.abspath(config.docs_dir), _repo_root(config))
    return rel.replace(os.sep, "/")


def on_files(files, config):
    """Publish the shared repository assets/ folder (images) with the site."""
    root = _repo_root(config)
    assets_dir = os.path.join(root, SHARED_ASSETS_DIR)
    if not os.path.isdir(assets_dir):
        return files
    for dirpath, _dirnames, filenames in os.walk(assets_dir):
        for name in filenames:
            if name.lower().endswith(".md"):
                continue
            abs_path = os.path.join(dirpath, name)
            rel = os.path.relpath(abs_path, root).replace(os.sep, "/")
            if files.get_file_from_path(rel) is None:
                files.append(
                    File(rel, root, config.site_dir, config.use_directory_urls)
                )
    return files


def _rewrite_target(target: str, page_dir: str, docs_rel: str) -> str:
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:|^#|^/", target):
        return target  # absolute URL, anchor or site-absolute path
    path, sep, frag = target.partition("#")
    resolved = posixpath.normpath(posixpath.join(page_dir, path))
    if not resolved.startswith("../"):
        return target  # stays inside docs/: MkDocs handles it
    repo_path = posixpath.normpath(posixpath.join(docs_rel, page_dir, path))
    if repo_path.startswith("../"):
        return target  # outside the repository: leave as is
    if repo_path.startswith(SHARED_ASSETS_DIR + "/") and not repo_path.lower().endswith(".md"):
        # Served with the site by on_files(); link relative to the page source.
        local = posixpath.relpath(repo_path, page_dir or ".")
        return local + (sep + frag if sep else "")
    url = f"{REPO_URL}/blob/{BRANCH}/{repo_path}"
    return url + (sep + frag if sep else "")


def on_page_markdown(markdown, page, config, files):
    page_dir = posixpath.dirname(page.file.src_uri)
    docs_rel = _docs_rel(config)

    out = []
    in_fence = False
    lines = markdown.split("\n")
    for idx, line in enumerate(lines):
        if _FENCE.match(line):
            in_fence = not in_fence
            out.append(line)
            has_own_config = idx + 1 < len(lines) and lines[idx + 1].strip() == "---"
            if in_fence and line.strip().lower() == "```mermaid" and not has_own_config:
                # Render at natural size; wide diagrams scroll horizontally
                # instead of being shrunk to the content width. Diagrams with
                # their own front matter keep their settings.
                out += MERMAID_CONFIG
            continue
        if in_fence:
            out.append(line)
            continue
        if _LANG_BAR.match(line) and _LANG_LINK.search(line):
            continue  # replaced by the header language switcher
        line = _MD_TARGET.sub(
            lambda m: m.group(1) + _rewrite_target(m.group(2), page_dir, docs_rel) + m.group(3),
            line,
        )
        line = _HTML_TARGET.sub(
            lambda m: m.group(1) + _rewrite_target(m.group(2), page_dir, docs_rel) + m.group(3),
            line,
        )
        out.append(line)
    return "\n".join(_unnumber_chapter_lists(out))
