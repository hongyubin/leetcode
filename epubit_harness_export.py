#!/usr/bin/env python3
"""Export the purchased Epubit online reader as a local EPUB and audit completeness.

The output is for the purchaser's personal use only. The script preserves the source
API responses so the generated EPUB can be checked against the online reader data.
"""

from __future__ import annotations

import concurrent.futures
import hashlib
import html
import json
import mimetypes
import re
import shutil
import subprocess
import posixpath
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import zipfile
from collections import Counter, deque
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET

PROJECT_ID = "7432f7a1-40ce-4dd9-bbcf-71c40406bbc0"
READER_FOLDER_ID = "7d63e9b9-d8c7-4809-83b2-3a51c95c34a6"
BASE = "https://www.epubit.com"
CDN_PREFIX = "https://cdn.ptpress.cn/"
TITLE = "Harness工程实战：从零开始驾驭AI软件工程"
AUTHOR = "张建飞"
ISBN = "978-7-115-70180-0"
READER_URL = (
    f"{BASE}/onlineEbookReader?id={READER_FOLDER_ID}"
    f"&pid={PROJECT_ID}&isFalls=true&src=normal"
)
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
COOKIE_HEADER = ""

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "harness-book-local"
RAW_DIR = OUT_DIR / "raw"
SECTION_DIR = RAW_DIR / "sections"
IMAGE_DIR = OUT_DIR / "images"
MASTER_HTML = OUT_DIR / "Harness工程实战.html"
EPUB_PATH = ROOT / "Harness工程实战：从零开始驾驭AI软件工程.epub"
AUDIT_PATH = OUT_DIR / "completeness-audit.json"
README_PATH = OUT_DIR / "README.txt"
STYLE_PATH = OUT_DIR / "style.css"
METADATA_PATH = OUT_DIR / "metadata.xml"

URL_ATTR_RE = re.compile(
    r"(?P<attr>\b(?:src|data-src|data-original|poster|xlink:href)\s*=\s*"
    r"(?P<q>[\"'])(?P<url>https?://[^\"']+|//[^\"']+)(?P=q))",
    re.IGNORECASE,
)
CSS_URL_RE = re.compile(r"url\(\s*([\"']?)(https?://[^)\"']+|//[^)\"']+)\1\s*\)", re.IGNORECASE)
INLINE_SVG_IMAGE_RE = re.compile(
    r"(?is)<svg\b[^>]*>.*?<image\b[^>]*\bxlink:href\s*=\s*"
    r"[\"']([^\"']+)[\"'][^>]*>(?:\s*</image>)?.*?</svg>"
)
PRE_BLOCK_RE = re.compile(r"(?is)(?P<open><pre\b[^>]*>)(?P<body>.*?)(?P<close></pre>)")
RESOURCE_REFERENCE_RE = re.compile(
    r"(?P<full>(?P<attr>\b(?:src|href|xlink:href)\s*=\s*)"
    r"(?P<quote>[\"'])(?P<url>[^\"']+)(?P=quote))",
    re.IGNORECASE,
)


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.chunks: list[str] = []
        self._ignored = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in {"script", "style"}:
            self._ignored += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in {"script", "style"} and self._ignored:
            self._ignored -= 1

    def handle_data(self, data: str) -> None:
        if not self._ignored:
            self.chunks.append(data)

    @property
    def text(self) -> str:
        return "".join(self.chunks)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def json_write(path: Path, obj: object) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def request_bytes(url: str, *, binary_ok: bool = True, retries: int = 4) -> bytes:
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "*/*",
        "Referer": READER_URL,
    }
    host = urllib.parse.urlparse(url).hostname or ""
    if COOKIE_HEADER and (host == "epubit.com" or host.endswith(".epubit.com")):
        headers["Cookie"] = COOKIE_HEADER
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=45) as response:
                data = response.read()
                if not data:
                    raise RuntimeError("empty response")
                return data
        except Exception as exc:  # noqa: BLE001 - retry all transient URL errors
            last_error = exc
            if attempt + 1 < retries:
                time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"failed to fetch {url}: {last_error}")


def fetch_json(url: str, retries: int = 4) -> dict:
    data = request_bytes(url, retries=retries)
    return json.loads(data.decode("utf-8"))


def load_cookie_header_from_browser() -> str:
    """Read the active logged-in agent-browser session without persisting credentials."""
    result = subprocess.run(
        ["agent-browser", "--json", "cookies", "get"],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(result.stdout)
    pairs = [
        f"{cookie['name']}={cookie['value']}"
        for cookie in payload.get("data", {}).get("cookies", [])
        if cookie.get("domain", "").lstrip(".") == "epubit.com"
        or cookie.get("domain", "").endswith(".epubit.com")
    ]
    return "; ".join(pairs)


def normalize_url(url: str) -> str:
    url = url.strip()
    if url.startswith("//"):
        url = "https:" + url
    return url


def flatten_tree(nodes: list[dict]) -> list[dict]:
    queue: deque[dict] = deque(nodes)
    result: list[dict] = []
    while queue:
        node = queue.popleft()
        result.append(node)
        queue.extend(node.get("children") or [])
    return sorted(result, key=lambda n: str(n.get("levelCode", "")))


def node_depth(node: dict) -> int:
    level = str(node.get("levelCode", ""))
    if not level or len(level) % 4:
        return 1
    return len(level) // 4


def safe_display(value: object) -> str:
    return html.escape(str(value or ""), quote=True)


def extract_urls_from_content(content: str) -> list[str]:
    found: list[str] = []
    for match in URL_ATTR_RE.finditer(content):
        found.append(match.group("url"))
    for match in CSS_URL_RE.finditer(content):
        found.append(match.group(2))
    return [normalize_url(item) for item in found if item.startswith(("http://", "https://", "//"))]


def collect_section_urls(section_data: dict) -> list[str]:
    urls: list[str] = []
    for key in ("imgUrls",):
        value = section_data.get(key) or []
        if isinstance(value, str):
            value = [value]
        urls.extend(str(item) for item in value if item)
    for block in section_data.get("contents") or []:
        for key in ("imgUrlList", "showUrls", "outLinkList"):
            value = block.get(key) or []
            if isinstance(value, str):
                value = [value]
            urls.extend(str(item) for item in value if item)
        content = str(block.get("content") or block.get("editingContent") or "")
        urls.extend(extract_urls_from_content(content))
    return sorted({normalize_url(item) for item in urls if item.startswith(("http://", "https://", "//"))})


def extension_for(url: str, content_type: str | None, data: bytes) -> str:
    path = urllib.parse.urlparse(url).path.lower()
    suffix = Path(path).suffix
    if suffix and len(suffix) <= 6 and suffix.isascii() and suffix[1:].isalnum():
        return suffix
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"GIF87a") or data.startswith(b"GIF89a"):
        return ".gif"
    if data.startswith(b"RIF") and data[8:12] == b"WEBP":
        return ".webp"
    if data.startswith(b"%PDF-"):
        return ".pdf"
    guessed = mimetypes.guess_extension((content_type or "").split(";")[0].strip())
    return guessed or ".bin"


def download_assets(
    urls: list[str], asset_cache: dict[str, dict] | None = None
) -> tuple[dict[str, dict], list[dict]]:
    downloads: dict[str, dict] = {}
    failures: list[dict] = []
    asset_cache = asset_cache or {}

    def fetch_one(url: str) -> tuple[str, bytes, str | None]:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Referer": READER_URL})
        with urllib.request.urlopen(req, timeout=60) as response:
            return url, response.read(), response.headers.get("Content-Type")

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        future_map = {executor.submit(fetch_one, url): url for url in urls}
        for future in concurrent.futures.as_completed(future_map):
            url = future_map[future]
            try:
                cached = asset_cache.get(url) or {}
                cached_sha = str(cached.get("sha256") or "")
                cached_candidates = list(IMAGE_DIR.glob(cached_sha[:20] + ".*")) if cached_sha else []
                cached_file = cached_candidates[0] if cached_candidates else None
                if cached_file and cached_file.is_file():
                    data = cached_file.read_bytes()
                    content_type = str(cached.get("content_type") or "")
                else:
                    _, data, content_type = future.result()
                    cached = {}
                ext = extension_for(url, content_type, data)
                filename = f"{sha256_bytes(data)[:20]}{ext}"
                path = IMAGE_DIR / filename
                path.write_bytes(data)
                downloads[url] = {
                    "url": url,
                    "filename": filename,
                    "relative_path": f"images/{filename}",
                    "bytes": len(data),
                    "sha256": sha256_bytes(data),
                    "content_type": content_type or "",
                }
            except Exception as exc:  # noqa: BLE001
                failures.append({"url": url, "error": str(exc)})

    return downloads, failures


def inline_svg_images_to_img(content: str) -> str:
    """Replace single-image SVG wrappers with plain img elements.

    Pandoc preserves nested SVG image references verbatim, which produced an
    invalid internal path for the source cover wrapper. A direct img reference
    lets Pandoc place the bitmap in EPUB/media and rewrite it consistently.
    """
    return INLINE_SVG_IMAGE_RE.sub(
        lambda match: f'<img src="{safe_display(match.group(1))}">', content
    )


def split_long_pre_blocks(content: str, max_lines: int = 25) -> str:
    """Split long code blocks so EPUB readers can paginate them reliably.

    Apple Books allocated multiple pages to a very long monolithic <pre> block
    but failed to paint the continuation pages. Keeping source code in smaller
    blocks avoids that reader-specific pagination bug without changing the text.
    """
    def replace(match: re.Match[str]) -> str:
        body = match.group("body")
        lines = body.splitlines(keepends=True)
        if len(lines) <= max_lines:
            return match.group(0)
        chunks: list[str] = []
        for offset in range(0, len(lines), max_lines):
            chunk = "".join(lines[offset : offset + max_lines]).rstrip("\r\n")
            if chunk.strip():
                chunks.append(match.group("open") + chunk + match.group("close"))
        return "\n".join(chunks)

    return PRE_BLOCK_RE.sub(replace, content)


def extract_html_text(fragment: str) -> str:
    parser = TextExtractor()
    parser.feed(fragment)
    parser.close()
    return parser.text


def canonical_text(value: str) -> str:
    value = unicodedata.normalize("NFKC", value)
    replacements = {
        "“": '"',
        "”": '"',
        "‘": "'",
        "’": "'",
        "—": "-",
        "–": "-",
        "…": "...",
        "\u00a0": " ",
        "\u3000": " ",
    }
    for source, target in replacements.items():
        value = value.replace(source, target)
    return re.sub(r"\s+", "", value).lower()


def content_block_source_text(block: dict) -> tuple[str, str]:
    if block.get("isMarkdown"):
        raw = str(block.get("markdownContent") or "")
    else:
        raw = str(block.get("content") or block.get("editingContent") or "")
    return raw, extract_html_text(raw)


def first_source_heading_text(blocks: list[dict]) -> str:
    """Return the first heading in a section, including image alt text."""
    for block in blocks:
        raw, _ = content_block_source_text(block)
        match = re.search(r"(?is)<h[1-6][^>]*>(.*?)</h[1-6]>", raw)
        if not match:
            continue
        inner = match.group(1)
        inner = re.sub(
            r"(?is)<img\b[^>]*\balt=[\"']([^\"']*)[\"'][^>]*>",
            r"\1",
            inner,
        )
        inner = re.sub(r"(?s)<[^>]+>", " ", inner)
        text = extract_html_text(inner)
        if canonical_text(text):
            return text
    return ""


def safe_heading_id(index: int) -> str:
    return f"sec{index:04d}"


def build_master_html(nodes: list[dict], sections: dict[str, dict], downloads: dict[str, dict]) -> tuple[str, dict[str, list[str]]]:
    replacements_by_node: dict[str, list[str]] = {}
    all_replacements: dict[str, str] = {
        url: asset["relative_path"] for url, asset in downloads.items()
    }
    parts = [
        "<!doctype html>",
        '<html lang="zh-CN">',
        "<head>",
        '<meta charset="utf-8">',
        f"<title>{safe_display(TITLE)}</title>",
        "</head>",
        "<body>",
    ]
    node_file_positions: dict[str, int] = {}

    for index, node in enumerate(nodes, 1):
        node_id = str(node["id"])
        node_file_positions[node_id] = len(parts)
        depth = min(6, max(1, node_depth(node)))
        name = str(node.get("name") or "")
        section_data = sections.get(node_id, {}).get("data", {})
        blocks = section_data.get("contents") or []
        source_heading = first_source_heading_text(blocks)
        source_already_has_heading = canonical_text(source_heading) == canonical_text(name)
        parts.append(
            f'<section data-source-node-id="{safe_display(node_id)}" id="{safe_heading_id(index)}">'
        )
        # The source book often repeats the folder title as the first heading of
        # its content. Keep only the source heading in that case, avoiding
        # duplicate adjacent entries in the EPUB table of contents.
        if not source_already_has_heading:
            parts.append(f"<h{depth}>{safe_display(name)}</h{depth}>")
        for block_index, block in enumerate(blocks):
            raw, _ = content_block_source_text(block)
            rendered = raw
            node_replacements: list[str] = []
            for url in sorted(all_replacements, key=len, reverse=True):
                if url in rendered:
                    rendered = rendered.replace(url, all_replacements[url])
                    node_replacements.append(url)
            rendered = inline_svg_images_to_img(rendered)
            replacements_by_node[f"{node_id}:{block_index}"] = sorted(set(node_replacements))
            if block.get("isMarkdown"):
                rendered = f"<pre>{safe_display(rendered)}</pre>"
            rendered = split_long_pre_blocks(rendered)
            parts.append(
                f'<article data-source-block-id="{safe_display(block.get("id", ""))}">'
                f"{rendered}</article>"
            )
        if not blocks:
            parts.append('<p class="empty-folder">（本目录节点没有独立正文内容。）</p>')
        parts.append("</section>")

    parts.extend(["</body>", "</html>"])
    return "\n".join(parts), replacements_by_node


def write_support_files() -> Path:
    STYLE_PATH.write_text(
        """html { -webkit-text-size-adjust: 100%; }
body { font-family: "Songti SC", "Noto Serif CJK SC", serif; line-height: 1.72; margin: 0 5%; color: #191919; }
h1, h2, h3, h4, h5, h6 { font-family: "PingFang SC", "Noto Sans CJK SC", sans-serif; line-height: 1.35; margin: 1.8em 0 .7em; }
h1 { font-size: 1.75em; border-bottom: 2px solid #d8dbe2; padding-bottom: .3em; }
h2 { font-size: 1.45em; }
h3 { font-size: 1.25em; }
p { margin: .75em 0; text-align: justify; }
pre { background: #f5f6f8; border: 1px solid #dfe2e8; border-radius: 5px; padding: .8em; max-width: 100%; white-space: pre-wrap; overflow-wrap: anywhere; word-break: break-word; page-break-inside: auto; break-inside: auto; }
code, kbd, samp { font-family: Menlo, SFMono-Regular, Consolas, monospace; font-size: .92em; }
table { border-collapse: collapse; width: 100%; margin: 1em 0; }
th, td { border: 1px solid #c9ccd3; padding: .45em .6em; vertical-align: top; }
img, svg { max-width: 100%; height: auto; }
blockquote { border-left: 4px solid #b9bec9; margin: 1em 0; padding: .2em 1em; color: #414650; }
.empty-folder { color: #68717f; font-size: .9em; }
""",
        encoding="utf-8",
    )
    METADATA_PATH.write_text(
        f"""<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="BookId">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="BookId">urn:isbn:{ISBN}</dc:identifier>
    <dc:title>{TITLE}</dc:title>
    <dc:creator>{AUTHOR}</dc:creator>
    <dc:language>zh-CN</dc:language>
    <dc:publisher>人民邮电出版社</dc:publisher>
  </metadata>
</package>
""",
        encoding="utf-8",
    )
    return STYLE_PATH


def run_pandoc(cover_path: Path | None) -> None:
    command = [
        "pandoc",
        str(MASTER_HTML),
        "--from",
        "html",
        "--to",
        "epub3",
        "--toc",
        "--toc-depth=6",
        "--epub-chapter-level=1",
        "--epub-subdirectory=EPUB",
        "--resource-path",
        str(OUT_DIR),
        "--css",
        str(STYLE_PATH),
        "--epub-metadata",
        str(METADATA_PATH),
        "--metadata",
        f"title={TITLE}",
        "--metadata",
        f"author={AUTHOR}",
        "--metadata",
        "lang=zh-CN",
        "--output",
        str(EPUB_PATH),
    ]
    if cover_path and cover_path.exists():
        command.extend(["--epub-cover-image", str(cover_path)])
    subprocess.run(command, check=True, cwd=OUT_DIR)


def broken_resource_references(entries: dict[str, bytes]) -> list[dict]:
    """Return internal package references that cannot be resolved."""
    broken: list[dict] = []
    for name, data in entries.items():
        if not name.lower().endswith((".xhtml", ".html", ".svg", ".opf", ".ncx")):
            continue
        text = data.decode("utf-8", errors="replace")
        for match in RESOURCE_REFERENCE_RE.finditer(text):
            value = match.group("url")
            if re.match(r"^(?:https?|mailto|data|tel|isbn):", value, re.IGNORECASE) or value.startswith("#"):
                continue
            without_fragment = value.split("#", 1)[0]
            if not without_fragment:
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(name), without_fragment))
            if target not in entries:
                broken.append(
                    {
                        "from": name,
                        "attribute": match.group("attr").strip(),
                        "value": value,
                        "resolved_target": target,
                    }
                )
    return broken


def repair_epub_resource_references(path: Path) -> tuple[dict[str, bytes], list[dict]]:
    """Repair broken media paths by matching the referenced basename in EPUB/media."""
    entries = epub_entries(path)
    media_by_basename: dict[str, list[str]] = {}
    for name in entries:
        if name.startswith("EPUB/media/"):
            media_by_basename.setdefault(posixpath.basename(name), []).append(name)

    repairs: list[dict] = []
    for name, data in list(entries.items()):
        if not name.lower().endswith((".xhtml", ".html", ".svg", ".opf", ".ncx")):
            continue
        text = data.decode("utf-8", errors="replace")

        def replace_match(match: re.Match[str]) -> str:
            value = match.group("url")
            if re.match(r"^(?:https?|mailto|data|tel|isbn):", value, re.IGNORECASE) or value.startswith("#"):
                return match.group("full")
            without_fragment = value.split("#", 1)[0]
            if not without_fragment:
                return match.group("full")
            target = posixpath.normpath(posixpath.join(posixpath.dirname(name), without_fragment))
            if target in entries:
                return match.group("full")
            candidates = media_by_basename.get(posixpath.basename(without_fragment), [])
            if len(candidates) != 1:
                return match.group("full")
            actual = candidates[0]
            replacement = posixpath.relpath(actual, posixpath.dirname(name) or ".")
            if value.startswith("./") and not replacement.startswith("./"):
                replacement = "./" + replacement
            fragment = value.split("#", 1)[1] if "#" in value else ""
            replacement += ("#" + fragment) if fragment else ""
            repairs.append(
                {
                    "from": name,
                    "old_value": value,
                    "new_value": replacement,
                    "asset": actual,
                }
            )
            return match.group("attr") + match.group("quote") + replacement + match.group("quote")

        updated = RESOURCE_REFERENCE_RE.sub(replace_match, text)
        if updated != text:
            entries[name] = updated.encode("utf-8")

    if repairs:
        temporary = path.with_name(path.name + ".tmp")
        order = ["mimetype"] + [item for item in entries if item != "mimetype"]
        with zipfile.ZipFile(temporary, "w") as archive:
            for item in order:
                archive.writestr(
                    item,
                    entries[item],
                    compress_type=zipfile.ZIP_STORED if item == "mimetype" else zipfile.ZIP_DEFLATED,
                )
        temporary.replace(path)
        entries = epub_entries(path)
    return entries, repairs


def referenced_epub_asset_hashes(entries: dict[str, bytes]) -> set[str]:
    """Hash every media entry actually referenced by a package XML document."""
    referenced: set[str] = set()
    for name, data in entries.items():
        if not name.lower().endswith((".xhtml", ".html", ".svg", ".opf", ".ncx")):
            continue
        text = data.decode("utf-8", errors="replace")
        for match in RESOURCE_REFERENCE_RE.finditer(text):
            value = match.group("url")
            if re.match(r"^(?:https?|mailto|data|tel|isbn):", value, re.IGNORECASE) or value.startswith("#"):
                continue
            without_fragment = value.split("#", 1)[0]
            if not without_fragment:
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(name), without_fragment))
            if target in entries and target.startswith("EPUB/media/"):
                referenced.add(sha256_bytes(entries[target]))
    return referenced


def epub_entries(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as archive:
        return {info.filename: archive.read(info.filename) for info in archive.infolist()}


def validate_epub_structure(entries: dict[str, bytes]) -> dict:
    problems: list[str] = []
    if "mimetype" not in entries:
        problems.append("missing mimetype")
    elif entries["mimetype"] != b"application/epub+zip":
        problems.append("incorrect mimetype content")
    container_path = "META-INF/container.xml"
    if container_path not in entries:
        problems.append("missing META-INF/container.xml")
    else:
        try:
            ET.fromstring(entries[container_path])
        except ET.ParseError as exc:
            problems.append(f"invalid container.xml: {exc}")
    opf_paths = [name for name in entries if name.lower().endswith(".opf")]
    if len(opf_paths) != 1:
        problems.append(f"expected one OPF, found {len(opf_paths)}")
        return {"ok": False, "problems": problems, "opf_path": None}
    opf_path = opf_paths[0]
    try:
        root = ET.fromstring(entries[opf_path])
    except ET.ParseError as exc:
        problems.append(f"invalid OPF: {exc}")
        return {"ok": False, "problems": problems, "opf_path": opf_path}
    ns = {"opf": "http://www.idpf.org/2007/opf"}
    hrefs = []
    for item in root.findall(".//opf:manifest/opf:item", ns):
        href = item.attrib.get("href")
        if href:
            resolved = str(Path(opf_path).parent / href).replace("\\", "/")
            hrefs.append(posixpath.normpath(resolved))
    for href in hrefs:
        if href not in entries:
            problems.append(f"manifest href missing: {href}")
    return {
        "ok": not problems,
        "problems": problems,
        "opf_path": opf_path,
        "manifest_count": len(hrefs),
        "xhtml_count": sum(1 for name in entries if name.lower().endswith((".xhtml", ".html"))),
        "entry_count": len(entries),
    }


def extract_epub_text(entries: dict[str, bytes]) -> str:
    chunks: list[str] = []
    for name, data in sorted(entries.items()):
        if name.lower().endswith((".xhtml", ".html", ".htm")):
            text = data.decode("utf-8", errors="replace")
            body_match = re.search(r"(?is)<body[^>]*>(.*?)</body>", text)
            fragment = body_match.group(1) if body_match else text
            parser = TextExtractor()
            parser.feed(fragment)
            parser.close()
            chunks.append(parser.text)
    return "".join(chunks)


def epub_code_block_metrics(entries: dict[str, bytes]) -> dict:
    counts: list[int] = []
    for name, data in entries.items():
        if not name.lower().endswith((".xhtml", ".html")):
            continue
        text = data.decode("utf-8", errors="replace")
        for match in re.finditer(r"(?is)<pre\b[^>]*>(.*?)</pre>", text):
            body = re.sub(r"(?is)<[^>]+>", "", match.group(1))
            body = html.unescape(body)
            counts.append(len(body.splitlines()))
    return {
        "code_blocks": len(counts),
        "max_lines": max(counts, default=0),
    }


def read_zip_sha_paths(entries: dict[str, bytes]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for name, data in entries.items():
        result.setdefault(sha256_bytes(data), []).append(name)
    return result


def analyze_epub_toc(entries: dict[str, bytes]) -> dict:
    nav_names = [name for name in entries if name.lower().endswith("nav.xhtml")]
    if not nav_names:
        return {"toc_entries": 0, "adjacent_duplicate_toc_entries": [], "ok": False}
    root = ET.fromstring(entries[nav_names[0]])
    ns = {"x": "http://www.w3.org/1999/xhtml", "epub": "http://www.idpf.org/2007/ops"}
    toc = None
    for nav in root.findall(".//x:nav", ns):
        if nav.attrib.get("{http://www.idpf.org/2007/ops}type") == "toc":
            toc = nav
            break
    if toc is None:
        return {"toc_entries": 0, "adjacent_duplicate_toc_entries": [], "ok": False}
    labels = [
        "".join(anchor.itertext()).strip()
        for anchor in toc.findall(".//x:a", ns)
    ]
    duplicates = []
    for previous, current in zip(labels, labels[1:]):
        if canonical_text(previous) and canonical_text(previous) == canonical_text(current):
            duplicates.append({"previous": previous, "current": current})
    return {
        "toc_entries": len(labels),
        "adjacent_duplicate_toc_entries": duplicates,
        "ok": not duplicates,
    }


def main() -> int:
    OUT_DIR.mkdir(exist_ok=True)
    global COOKIE_HEADER
    SECTION_DIR.mkdir(parents=True, exist_ok=True)
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)

    project_cache = RAW_DIR / "project.json"
    tree_cache = RAW_DIR / "ebookFolderTree.json"
    project_response = (
        json.loads(project_cache.read_text(encoding="utf-8"))
        if project_cache.exists()
        else fetch_json(f"{BASE}/pubcloud/content/onlineProject/getById?id={PROJECT_ID}")
    )
    project = project_response.get("data") or {}
    tree_response = (
        json.loads(tree_cache.read_text(encoding="utf-8"))
        if tree_cache.exists()
        else fetch_json(f"{BASE}/pubcloud/content/front/ebookFolderTree?projectId={PROJECT_ID}")
    )
    nodes = flatten_tree(tree_response.get("data") or [])
    if not project_cache.exists():
        json_write(project_cache, project_response)
    if not tree_cache.exists():
        json_write(tree_cache, tree_response)
    if any(
        not (SECTION_DIR / f"{index:04d}-{node['id']}.json").exists()
        for index, node in enumerate(nodes, 1)
    ):
        COOKIE_HEADER = load_cookie_header_from_browser()
        if "SESSION=" not in COOKIE_HEADER:
            raise RuntimeError("logged-in Epubit SESSION cookie was not found in the browser")

    if tree_response.get("code") != "0":
        raise RuntimeError("folder tree API returned failure")
    if len(nodes) != int(project.get("resourceCount") or len(nodes)):
        raise RuntimeError(
            f"source count mismatch: tree={len(nodes)}, project.resourceCount={project.get('resourceCount')}"
        )

    sections: dict[str, dict] = {}
    fetch_problems: list[dict] = []
    for index, node in enumerate(nodes, 1):
        node_id = str(node["id"])
        cached_path = SECTION_DIR / f"{index:04d}-{node_id}.json"
        url = (
            f"{BASE}/pubcloud/content/front/getContentsByFolderId"
            f"?folderId={urllib.parse.quote(node_id)}&projectId={PROJECT_ID}&src=normal"
        )
        try:
            response = json.loads(cached_path.read_text(encoding="utf-8")) if cached_path.exists() else fetch_json(url)
            data = response.get("data") or {}
            if response.get("code") != "0":
                raise RuntimeError(f"API code={response.get('code')}")
            folder = data.get("folder") or {}
            if str(folder.get("id")) != node_id:
                raise RuntimeError("returned folder id mismatch")
            sections[node_id] = response
            if not cached_path.exists():
                json_write(cached_path, response)
            print(f"fetched {index}/{len(nodes)} {node.get('name')}", flush=True)
        except Exception as exc:  # noqa: BLE001
            fetch_problems.append({"node_id": node_id, "name": node.get("name"), "error": str(exc)})
            print(f"FAILED {index}/{len(nodes)} {node.get('name')}: {exc}", file=sys.stderr, flush=True)
        time.sleep(0.04)

    if fetch_problems:
        json_write(RAW_DIR / "fetch_problems.json", fetch_problems)
        raise RuntimeError(f"{len(fetch_problems)} section fetches failed; rerun after network issue")

    all_urls = sorted({url for response in sections.values() for url in collect_section_urls(response.get("data") or {})})
    print(f"downloading {len(all_urls)} referenced assets", flush=True)
    previous_audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8")) if AUDIT_PATH.exists() else {}
    asset_cache = {item.get("url", ""): item for item in previous_audit.get("assets", [])}
    downloads, download_failures = download_assets(all_urls, asset_cache)
    json_write(RAW_DIR / "asset_failures.json", download_failures)
    if download_failures:
        raise RuntimeError(f"{len(download_failures)} assets failed to download")

    master_html, replacements_by_node = build_master_html(nodes, sections, downloads)
    MASTER_HTML.write_text(master_html, encoding="utf-8")
    style_path = write_support_files()

    cover_candidates = [
        asset["relative_path"] for url, asset in downloads.items() if "cover" in url.lower()
    ]
    cover_rel = cover_candidates[0] if cover_candidates else next(iter(downloads.values()), {}).get("relative_path")
    cover_path = OUT_DIR / cover_rel if cover_rel else None
    run_pandoc(cover_path)

    entries, reference_repairs = repair_epub_resource_references(EPUB_PATH)
    broken_references = broken_resource_references(entries)
    referenced_asset_hashes = referenced_epub_asset_hashes(entries)
    code_metrics = epub_code_block_metrics(entries)
    structure = validate_epub_structure(entries)
    toc_audit = analyze_epub_toc(entries)
    epub_text = extract_epub_text(entries)
    epub_canonical = canonical_text(epub_text)
    epub_sha_paths = read_zip_sha_paths(entries)

    node_audit: list[dict] = []
    missing_nodes: list[str] = []
    missing_blocks: list[dict] = []
    total_blocks = 0
    empty_blocks = 0
    image_only_blocks = 0
    for index, node in enumerate(nodes, 1):
        node_id = str(node["id"])
        section_data = sections[node_id].get("data") or {}
        blocks = section_data.get("contents") or []
        node_name = str(node.get("name") or "")
        heading_present = canonical_text(node_name) in epub_canonical
        block_results: list[dict] = []
        for block_index, block in enumerate(blocks):
            total_blocks += 1
            raw, source_text = content_block_source_text(block)
            source_norm = canonical_text(source_text)
            urls = replacements_by_node.get(f"{node_id}:{block_index}", [])
            images_present = all(
                downloads[url]["sha256"] in referenced_asset_hashes
                for url in urls
                if url in downloads
            )
            if not source_norm:
                empty_blocks += 1
                if urls:
                    image_only_blocks += 1
                text_present = True
            else:
                text_present = source_norm in epub_canonical
            present = text_present and images_present
            if not present:
                missing_blocks.append(
                    {
                        "node_id": node_id,
                        "node_name": node_name,
                        "block_index": block.get("index", block_index),
                        "block_id": block.get("id"),
                        "text_present": text_present,
                        "images_present": images_present,
                        "source_sha256": sha256_text(raw),
                    }
                )
            block_results.append(
                {
                    "block_id": block.get("id"),
                    "source_index": block.get("index", block_index),
                    "source_characters": len(source_text),
                    "source_html_sha256": sha256_text(raw),
                    "text_present": text_present,
                    "referenced_assets": len(urls),
                    "assets_present": images_present,
                    "present": present,
                }
            )
        node_ok = heading_present and all(item["present"] for item in block_results)
        if not node_ok:
            missing_nodes.append(node_name)
        node_audit.append(
            {
                "levelCode": node.get("levelCode"),
                "node_id": node_id,
                "name": node_name,
                "depth": node_depth(node),
                "heading_present": heading_present,
                "source_block_count": len(blocks),
                "all_blocks_present": all(item["present"] for item in block_results),
                "blocks": block_results,
            }
        )

    missing_assets = []
    unreferenced_assets = []
    for url, asset in sorted(downloads.items()):
        if asset["sha256"] not in epub_sha_paths:
            missing_assets.append({"url": url, "sha256": asset["sha256"]})
        elif asset["sha256"] not in referenced_asset_hashes:
            unreferenced_assets.append({"url": url, "sha256": asset["sha256"]})

    counts = Counter(block.get("type") for response in sections.values() for block in response["data"].get("contents") or [])
    expected_content_count = sum(len(response["data"].get("contents") or []) for response in sections.values())
    generated_blocks_in_master = master_html.count("<article ")
    hard_checks = {
        "tree_api_code_zero": tree_response.get("code") == "0",
        "all_section_fetches_succeeded": not fetch_problems,
        "tree_count_matches_project_resource_count": len(nodes) == int(project.get("resourceCount") or -1),
        "all_217_folders_present": len(nodes) == 217,
        "all_source_nodes_have_audit_record": len(node_audit) == len(nodes),
        "master_article_count_matches_source_block_count": generated_blocks_in_master == expected_content_count,
        "all_source_blocks_present_in_epub": not missing_blocks,
        "all_node_headings_present_in_epub": not missing_nodes,
        "all_referenced_assets_downloaded": not download_failures,
        "all_downloaded_assets_present_in_epub": not missing_assets,
        "all_source_assets_referenced_in_epub": not unreferenced_assets,
        "epub_resource_references_resolve": not broken_references,
        "epub_structure_valid": bool(structure.get("ok")),
        "epub_toc_has_no_adjacent_duplicates": bool(toc_audit.get("ok")),
        "epub_code_blocks_are_reader_paginated": 0 < code_metrics["max_lines"] <= 30,
    }
    audit = {
        "source": {
            "reader_url": READER_URL,
            "project_id": PROJECT_ID,
            "title": project.get("ubookName") or TITLE,
            "file_type": project.get("fileType"),
            "resource_count": int(project.get("resourceCount") or 0),
            "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
        },
        "counts": {
            "source_tree_nodes": len(nodes),
            "fetched_sections": len(sections),
            "source_content_blocks": expected_content_count,
            "master_content_blocks": generated_blocks_in_master,
            "empty_or_asset_only_blocks": empty_blocks,
            "asset_only_blocks": image_only_blocks,
            "unique_referenced_assets": len(all_urls),
            "downloaded_assets": len(downloads),
            "epub_entries": len(entries),
            "epub_manifest_items": structure.get("manifest_count"),
            "epub_xhtml_files": structure.get("xhtml_count"),
            "epub_toc_entries": toc_audit.get("toc_entries", 0),
            "epub_resource_repairs": len(reference_repairs),
            "epub_broken_resource_references": len(broken_references),
            "epub_code_blocks": code_metrics["code_blocks"],
            "max_epub_code_block_lines": code_metrics["max_lines"],
            "content_block_types": dict(sorted(counts.items())),
        },
        "hard_checks": hard_checks,
        "all_checks_passed": all(hard_checks.values()),
        "structure": structure,
        "toc": toc_audit,
        "code_blocks": code_metrics,
        "resource_reference_repairs": reference_repairs,
        "broken_resource_references": broken_references,
        "missing_nodes": missing_nodes,
        "missing_blocks": missing_blocks,
        "missing_assets": missing_assets,
        "unreferenced_assets": unreferenced_assets,
        "asset_failures": download_failures,
        "nodes": node_audit,
        "assets": [
            {
                "url": asset["url"],
                "sha256": asset["sha256"],
                "bytes": asset["bytes"],
                "present_in_epub": asset["sha256"] in epub_sha_paths,
                "referenced_in_epub": asset["sha256"] in referenced_asset_hashes,
            }
            for asset in sorted(downloads.values(), key=lambda item: item["url"])
        ],
    }
    json_write(AUDIT_PATH, audit)

    README_PATH.write_text(
        f"""{TITLE}
作者：{AUTHOR}
ISBN：{ISBN}
来源：异步社区已购在线阅读
生成时间：{datetime.now(timezone.utc).isoformat()}

文件说明：
1. ../Harness工程实战：从零开始驾驭AI软件工程.epub
   本地 EPUB 3 电子书。
2. Harness工程实战.html
   单文件 HTML 备份，图片位于本目录 images/。
3. completeness-audit.json
   完整性扫描报告，包含每个目录/内容块的校验结果。
4. raw/
   站点 API 原始 JSON 与资源清单，仅用于本地校验和个人备份。
5. images/
   从在线正文引用并下载的图片资源。

合规提示：本副本来自已购账号，仅供购买者个人离线阅读，请勿传播。
""",
        encoding="utf-8",
    )

    print(json.dumps({
        "epub": str(EPUB_PATH),
        "epub_bytes": EPUB_PATH.stat().st_size,
        "counts": audit["counts"],
        "hard_checks": hard_checks,
        "all_checks_passed": audit["all_checks_passed"],
    }, ensure_ascii=False, indent=2))
    if not audit["all_checks_passed"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
