import importlib.util
import json
import shutil
import subprocess
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1]


def load_validator():
    spec = importlib.util.spec_from_file_location(
        "validate_frontmatter", ROOT / "scripts/validate_frontmatter.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class JsonLdParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.json_ld = []
        self._in_json_ld = False
        self._buf = []

    def handle_starttag(self, tag, attrs):
        if tag == "script" and dict(attrs).get("type") == "application/ld+json":
            self._in_json_ld = True
            self._buf = []

    def handle_data(self, data):
        if self._in_json_ld:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._in_json_ld:
            self.json_ld.append(json.loads("".join(self._buf)))
            self._in_json_ld = False


class LivingArticleValidatorTests(unittest.TestCase):
    def setUp(self):
        self.validator = load_validator()

    def validate_text(self, content):
        with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            return self.validator.validate_frontmatter(handle.name)

    def test_accepts_day_one_and_updated_living_articles(self):
        for lastmod in ("2026-12-21T12:00:00-05:00", "2027-01-15T09:00:00-05:00"):
            with self.subTest(lastmod=lastmod):
                errors = self.validate_text(
                    f"""---
title: Living Model Guide
date: 2026-12-21T12:00:00-05:00
lastmod: {lastmod}
reviewed_at: 2026-12-21
slug: living-model-guide
author: Yoonsoo Park
description: Living guide for video models.
maintenance_status: living
categories:
  - AI
tags:
  - AI
  - Measured
  - CLI
---
Body
"""
                )
                self.assertEqual(errors, [])

    def test_requires_lastmod_reviewed_at_and_evergreen_slug(self):
        errors = self.validate_text(
            """---
title: Incomplete Living Guide
date: 2026-12-21
author: Yoonsoo Park
description: Missing living fields.
maintenance_status: living
categories:
  - AI
tags:
  - AI
  - Measured
  - CLI
---
Body
"""
        )
        self.assertTrue(any("lastmod" in e for e in errors))
        self.assertTrue(any("reviewed_at" in e for e in errors))
        self.assertTrue(any("slug" in e for e in errors))

    def test_rejects_date_prefixed_slug_and_backdated_lastmod(self):
        errors = self.validate_text(
            """---
title: Bad Living Guide
date: 2026-12-21
lastmod: 2026-12-20
reviewed_at: 2026-12-21
slug: 2026-12-21-bad-slug
author: Yoonsoo Park
description: Bad dates and slug.
maintenance_status: living
categories:
  - AI
tags:
  - AI
  - Measured
  - CLI
---
Body
"""
        )
        self.assertTrue(any("date prefix" in e for e in errors))
        self.assertTrue(any("earlier than its publication date" in e for e in errors))

    def test_rejects_unknown_maintenance_status(self):
        errors = self.validate_text(
            """---
title: Typo Status
date: 2026-12-21
author: Yoonsoo Park
description: Typo status.
maintenance_status: livng
categories:
  - AI
tags:
  - AI
  - Measured
  - CLI
---
Body
"""
        )
        self.assertTrue(any("Unknown maintenance_status" in e for e in errors))


class LivingArticleTemplateAndSeoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.output_dir = Path(tempfile.mkdtemp(prefix="yopa-living-seo-test-"))
        subprocess.run(
            [
                "hugo",
                "--gc",
                "--minify",
                "--environment",
                "production",
                "--cacheDir",
                str(cls.output_dir / ".hugo-cache"),
                "--destination",
                str(cls.output_dir),
            ],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.output_dir)

    def test_templates_render_living_badge_across_surfaces(self):
        for rel in (
            "layouts/_default/single.html",
            "layouts/index.html",
            "layouts/_default/list.html",
            "layouts/_default/archives.html",
        ):
            with self.subTest(path=rel):
                text = (ROOT / rel).read_text(encoding="utf-8")
                self.assertIn('eq .Params.maintenance_status "living"', text)
                self.assertIn("maintenance-badge-living", text)
        explore_js = (ROOT / "static/js/explore.js").read_text(encoding="utf-8")
        self.assertIn('article.maintenance_status === "living"', explore_js)

    def test_higgsfield_living_guide_builds_with_evergreen_url_and_seo_metadata(self):
        page_path = self.output_dir / "blog/higgsfield-video-model-guide.html"
        self.assertTrue(page_path.is_file(), "Living guide must build at its evergreen slug URL")

        html = page_path.read_text(encoding="utf-8")
        self.assertIn("maintenance-living-notice", html)
        self.assertIn("Living guide", html)
        self.assertIn('href=#update-log', html)
        self.assertIn('id=update-log', html)

        parser = JsonLdParser()
        parser.feed(html)
        postings = [item for item in parser.json_ld if item.get("@type") == "BlogPosting"]
        self.assertEqual(len(postings), 1)
        posting = postings[0]
        self.assertEqual(posting["datePublished"], "2026-12-21T12:00:00-05:00")
        self.assertEqual(posting["dateModified"], "2026-12-21T12:00:00-05:00")
        self.assertTrue(posting["mainEntityOfPage"]["@id"].endswith("/blog/higgsfield-video-model-guide.html"))

        # Verify sitemap includes the evergreen URL with matching lastmod
        sitemap = ElementTree.parse(self.output_dir / "en/sitemap.xml").getroot()
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        entries = {
            url.findtext("sm:loc", namespaces=ns): url.findtext("sm:lastmod", namespaces=ns)
            for url in sitemap.findall("sm:url", namespaces=ns)
        }
        expected_loc = "https://www.yopa.page/blog/higgsfield-video-model-guide.html"
        self.assertIn(expected_loc, entries)
        self.assertEqual(entries[expected_loc], "2026-12-21T12:00:00-05:00")

        # Verify living guide badge appears on home and articles archive
        for surface in ("index.html", "articles.html"):
            with self.subTest(surface=surface):
                surface_html = (self.output_dir / surface).read_text(encoding="utf-8")
                self.assertIn("higgsfield-video-model-guide.html", surface_html)
                self.assertIn("maintenance-badge-living", surface_html)


if __name__ == "__main__":
    unittest.main()
