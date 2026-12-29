"""Check the editable sections and both editions of the one-page site."""
import base64
import hashlib
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urljoin

from build import ROOT, public_file, render_page, standalone


class PageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = render_page()
        cls.export = standalone(cls.page).decode("utf-8")

    def test_index_is_current(self):
        self.assertEqual((ROOT / "index.html").read_bytes(), self.page.encode("utf-8"),
                         "Run python3 build.py to update the static index.")

    def test_all_sections_are_in_reading_order(self):
        files = [path.stem for path in (ROOT / "pages").glob("*.html")]
        for html in (self.page, self.export):
            self.assertTrue(html.startswith("<!DOCTYPE html>"))
            self.assertEqual(html.count("<main>"), 1)
            self.assertEqual(len(re.findall(r"<h1\b", html)), 1)
            self.assertIn("connect-src 'none'", html)
            self.assertIn("form-action 'none'", html)
            menu = html.partition("<nav ")[2].partition("</nav>")[0]
            links = re.findall(r'href="#([^"]+)"', menu)
            sections = re.findall(r'<section id="([^"]+)"', html)
            self.assertEqual(links, sections)
            self.assertCountEqual(sections, files)
            self.assertEqual(sections[0], "summary")
            self.assertEqual(sections[-1], "press")
            self.assertEqual(len(sections), 16)
            self.assertEqual(html.count('<figure class="graphic '), 18)
            ids = re.findall(r'\bid="([^"]+)"', html)
            self.assertEqual(len(ids), len(set(ids)))
            for target in re.findall(r'<a [^>]*href="([^"]*)"', html):
                if not target.startswith("https://"):
                    self.assertIn(target, ["#" + slug for slug in sections])

    def test_presentation_content(self):
        for html in (self.page, self.export):
            main = html.partition("<main>")[2].partition("</main>")[0]
            self.assertIn("<dt>Legal Name</dt><dd>DeepSigma Inc.</dd>", main)
            self.assertIn("payable by DeepSigma Inc.", main)
            self.assertNotIn('class="brief"', main)
            self.assertNotRegex(main, r"<(?:form|input|select|textarea)\b")
            labels = re.findall(r'<div class="(?:category|group)">([^<]+)</div>', html)
            self.assertEqual(set(labels), {"Investor information"})

    def test_section_changes_are_read_on_refresh(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            shutil.copy(ROOT / "template.html", root)
            shutil.copytree(ROOT / "pages", root / "pages")
            self.assertEqual(render_page(root), self.page)
            team = root / "pages" / "team.html"
            updated = team.read_text(encoding="utf-8").replace(
                "</section>", "<p>Updated biography</p></section>")
            team.write_text(updated, encoding="utf-8")
            self.assertIn("Updated biography", render_page(root))
            team.unlink()
            with self.assertRaises(ValueError):
                render_page(root)

    def test_assets_are_local(self):
        self.assertNotIn(";base64,", self.page)
        for url in re.findall(r'(?:href|src)="([^"]+)"', self.page):
            if url.startswith(("#", "https://")):
                continue
            self.assertTrue(url.startswith("assets/"), url)
            self.assertIsNotNone(public_file("/" + url), url)
        for path in (ROOT / "assets" / "css").glob("*.css"):
            for name in re.findall(r'url\(([^)]+)\)', path.read_text(encoding="utf-8")):
                url = urljoin("/assets/css/" + path.name, name.strip("\"'"))
                self.assertIsNotNone(public_file(url), url)

    def test_export_embeds_all_assets_and_allows_only_bundled_scripts(self):
        self.assertNotIn("assets/", self.export)
        self.assertNotIn("<script src=", self.export)
        self.assertIn("data:font/woff;base64,", self.export)
        self.assertIn("data:image/webp;base64,", self.export)
        scripts = re.findall(r"<script>(.*?)</script>", self.export, re.S)
        self.assertEqual(len(scripts), self.page.count("<script src="))
        self.assertTrue(scripts)
        for script in scripts:
            digest = hashlib.sha256(script.encode("utf-8")).digest()
            self.assertIn("'sha256-" + base64.b64encode(digest).decode("ascii") + "'", self.export)
