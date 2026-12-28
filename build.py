"""Assemble the scrollable presentation and its self-contained offline edition."""

import base64
import hashlib
import re
from pathlib import Path
from textwrap import indent


ROOT = Path(__file__).resolve().parent
HTML = "text/html; charset=utf-8"
MIME = {
    ".html": HTML,
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".woff": "font/woff",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".txt": "text/plain; charset=utf-8",
}

ASSET_DIRS = {
    "/assets/css": (".css",),
    "/assets/js": (".js",),
    "/assets/images": (".png", ".jpg", ".jpeg", ".webp", ".svg"),
    "/assets/fonts": (".woff",),
}


def public_file(url, root=ROOT):
    """Only static assets are served directly. Sections are inputs to render_page."""
    directory, _, name = url.rpartition("/")
    if url != "/assets/fonts/OFL.txt" and not name.endswith(ASSET_DIRS.get(directory, ())):
        return None
    if not re.fullmatch(r"[\w-][\w.-]*", name):
        return None
    path = root / url[1:]
    if path.is_file() and path.resolve() == path:
        return path
    return None


def read_source(path):
    if not path.is_file() or path.resolve() != path:
        raise ValueError(f"Missing site source: {path.name}")
    return path.read_text(encoding="utf-8")


def section_ids(template):
    """The table of contents sets the reading order for all three outputs."""
    menu = template.partition('<nav id="toc"')[2].partition("</nav>")[0]
    ids = re.findall(r'href="#([\w-]+)"', menu)
    if not ids or ids[0] != "summary" or len(ids) != len(set(ids)):
        raise ValueError("Check the table of contents in template.html")
    return ids


def render_page(root=ROOT):
    template = read_source(root / "template.html")
    marker = "      <!-- sections -->"
    if template.count(marker) != 1:
        raise ValueError("Expected one section placeholder in template.html")
    sections = []
    for slug in section_ids(template):
        section = read_source(root / "pages" / (slug + ".html")).strip()
        if not section.startswith(f'<section id="{slug}"') or not section.endswith("</section>"):
            raise ValueError(f"Check the section in pages/{slug}.html")
        sections.append(indent(section, "      "))
    return template.replace(marker, "\n\n".join(sections))


def standalone(page, root=ROOT):
    """Embed the same styles, scripts, fonts and pictures as the live page."""
    def asset(url):
        file = public_file("/" + url, root)
        if file is None:
            raise ValueError(f"Missing asset: {url}")
        return file

    def data_url(url):
        file = asset(url)
        payload = base64.b64encode(file.read_bytes()).decode("ascii")
        return f"data:{MIME[file.suffix]};base64,{payload}"

    def inline_style(match):
        css = asset(match[1]).read_text(encoding="utf-8")
        css = re.sub(r"""url\(['"]?\.\./((?:images|fonts)/[\w.-]+)['"]?\)""",
                     lambda m: "url(" + data_url("assets/" + m[1]) + ")", css)
        return "<style>\n" + css + "\n</style>"

    hashes = []

    def inline_script(match):
        script = asset(match[1]).read_text(encoding="utf-8")
        digest = hashlib.sha256(script.encode("utf-8")).digest()
        hashes.append("'sha256-" + base64.b64encode(digest).decode("ascii") + "'")
        return "<script>" + script + "</script>"

    page = re.sub(r'(src|href)="(assets/images/[^"]+)"',
                  lambda m: f'{m[1]}="{data_url(m[2])}"', page)
    page = re.sub(r'<link rel="stylesheet" href="(assets/css/[^"]+\.css)">', inline_style, page)
    page = re.sub(r'<script src="(assets/js/[^"]+\.js)"></script>', inline_script, page)
    page = page.replace("script-src 'self'", "script-src " + " ".join(hashes))
    license_text = asset("assets/fonts/OFL.txt").read_text(encoding="utf-8")
    return page.replace("</body>", "<!-- DM Sans\n" + license_text + "-->\n</body>").encode("utf-8")


if __name__ == "__main__":
    html = render_page()
    export = standalone(html)
    (ROOT / "index.html").write_bytes(html.encode("utf-8"))
    output = ROOT / "dist" / "standalone.html"
    output.parent.mkdir(exist_ok=True)
    output.write_bytes(export)
    print(f"Wrote index.html and {output.relative_to(ROOT)}")
