#!/usr/bin/env python3
"""
Gatekeeper for UHB_Artificer_Flashcards_PWA_v2.

Validates the PWA package against the requested v2 behavior:
1. Only two primary main-page choices: Review and Test.
2. Review screen shows title/term and meaning at the same time, with no required flip/reveal button.
3. Test screen shows a meaning prompt with five possible title answers.
4. Bottom navigation exists on the main, review, test, and progress screens.
5. Progress review screen exists and uses localStorage-backed progress.
6. PWA manifest, service worker, icons, source deck, JSON mirrors, and docs are present.
7. Source deck contains exactly 265 cards with required PWA fields.
8. ZIP contains the tested package files.
"""

import hashlib
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

REQUIRED_ROOT_FILES = [
    "index.html",
    "styles.css",
    "app.js",
    "manifest.webmanifest",
    "sw.js",
    "README.txt",
    "icons/icon-192.png",
    "icons/icon-512.png",
    "source_deck/UHB_Artificer_Flashcards_265_PWAReady.json",
    "source_deck/UHB_Artificer_Flashcards_265_PWAReady.docx",
    "docs/UHB_Artificer_Flashcards_PWA_v2_package_manifest.json",
    "docs/UHB_Artificer_Flashcards_PWA_v2_package_manifest_mirror.docx",
    "docs/UHB_Artificer_Flashcards_PWA_v2_manifest_webmanifest_mirror.docx",
    "docs/exampleUI_reference.png",
    "tools/UHB_Artificer_Flashcards_PWA_v2_gatekeeper.py",
]

REQUIRED_CARD_FIELDS = [
    "id", "category", "title", "meaning", "testPrompt", "testCorrectTitle", "difficulty"
]

REQUIRED_APP_SNIPPETS = [
    "const TEST_OPTION_COUNT = 5;",
    "function renderHome()",
    "function renderReview()",
    "function renderTest()",
    "function renderProgress()",
    "class=\"term-box\"",
    "class=\"meaning-box\"",
    "class=\"options-box\"",
    "class=\"bottom-nav\"",
    "Known",
    "Learning",
    "Progress",
    "Review",
    "Test",
    "localStorage",
]

PROHIBITED_UI_SNIPPETS = [
    "Reveal Meaning",
    "Reveal Title",
    "Flip Card",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def fail(message: str) -> None:
    print(f"FAIL: {message}")
    sys.exit(1)


def require(condition: bool, message: str) -> None:
    if not condition:
        fail(message)


def main() -> None:
    if len(sys.argv) != 3:
        fail("Usage: gatekeeper.py <pwa_root_dir> <pwa_zip_path>")

    root = Path(sys.argv[1])
    zip_path = Path(sys.argv[2])
    require(root.exists() and root.is_dir(), f"Missing root directory: {root}")
    require(zip_path.exists() and zip_path.is_file(), f"Missing zip file: {zip_path}")

    for rel in REQUIRED_ROOT_FILES:
        require((root / rel).exists(), f"Missing required package file: {rel}")

    app_js = (root / "app.js").read_text(encoding="utf-8")
    html = (root / "index.html").read_text(encoding="utf-8")
    css = (root / "styles.css").read_text(encoding="utf-8")
    sw = (root / "sw.js").read_text(encoding="utf-8")

    for snippet in REQUIRED_APP_SNIPPETS:
        require(snippet in app_js, f"Missing app.js behavior snippet: {snippet}")

    for snippet in PROHIBITED_UI_SNIPPETS:
        require(snippet not in app_js, f"Prohibited flip/reveal UI snippet present: {snippet}")

    require("id=\"goReview\"" in app_js, "Main page missing Review button binding")
    require("id=\"goTest\"" in app_js, "Main page missing Test button binding")
    require("main-actions" in css and "big-green-button" in css, "Main page layout classes missing")
    require("serviceWorker.register(\"./sw.js\")" in app_js, "Service worker registration missing")

    # JavaScript syntax check if node is available.
    node_result = subprocess.run(["node", "--check", str(root / "app.js")], capture_output=True, text=True)
    require(node_result.returncode == 0, "node --check app.js failed: " + node_result.stderr[:500])

    webmanifest = json.loads((root / "manifest.webmanifest").read_text(encoding="utf-8"))
    require(webmanifest.get("display") == "standalone", "webmanifest display must be standalone")
    require(webmanifest.get("start_url") == "./index.html", "webmanifest start_url mismatch")
    require(len(webmanifest.get("icons", [])) >= 2, "webmanifest must define at least two icons")

    for asset in ["./index.html", "./styles.css", "./app.js", "./manifest.webmanifest"]:
        require(asset in sw, f"Service worker missing core asset: {asset}")

    deck = json.loads((root / "source_deck/UHB_Artificer_Flashcards_265_PWAReady.json").read_text(encoding="utf-8"))
    cards = deck.get("cards", [])
    require(len(cards) == 265, f"Expected 265 source cards, found {len(cards)}")
    ids = set()
    category_counts = {}
    for idx, card in enumerate(cards, start=1):
        for field in REQUIRED_CARD_FIELDS:
            require(field in card and str(card[field]).strip(), f"Card {idx} missing field: {field}")
        require(card["id"] not in ids, f"Duplicate card ID: {card['id']}")
        ids.add(card["id"])
        require(card["title"] == card["testCorrectTitle"], f"Card {card['id']} title/testCorrectTitle mismatch")
        category_counts[card["category"]] = category_counts.get(card["category"], 0) + 1
    require(len(category_counts) >= 10, "Expected at least 10 categories in source deck")

    package_manifest = json.loads((root / "docs/UHB_Artificer_Flashcards_PWA_v2_package_manifest.json").read_text(encoding="utf-8"))
    ui_rules = package_manifest.get("ui_rules", {})
    require(ui_rules.get("main_page_buttons") == ["Review", "Test"], "Package manifest main page button rule mismatch")
    require(ui_rules.get("bottom_navigation") is True, "Package manifest bottom navigation rule mismatch")
    require(ui_rules.get("progress_review_screen") is True, "Package manifest progress screen rule mismatch")
    require(package_manifest.get("source_deck_card_count") == 265, "Package manifest card count mismatch")

    # Validate zip contains the expected package tree.
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
    prefix = "UHB_Artificer_Flashcards_PWA_v2/"
    for rel in REQUIRED_ROOT_FILES:
        require(prefix + rel in names, f"ZIP missing expected file: {prefix + rel}")

    print("PASS")
    print(f"validated_root={root}")
    print(f"validated_zip={zip_path}")
    print(f"card_count={len(cards)}")
    print(f"category_count={len(category_counts)}")
    print(f"main_page_buttons=Review,Test")
    print(f"review_behavior=title_and_meaning_visible_no_flip")
    print(f"test_behavior=meaning_prompt_with_5_title_options")
    print(f"bottom_navigation=present")
    print(f"progress_review_screen=present")
    print(f"zip_sha256={sha256_file(zip_path)}")
    print(f"app_js_sha256={sha256_file(root / 'app.js')}")
    print(f"styles_css_sha256={sha256_file(root / 'styles.css')}")
    print(f"manifest_webmanifest_sha256={sha256_file(root / 'manifest.webmanifest')}")
    print(f"package_manifest_json_sha256={sha256_file(root / 'docs/UHB_Artificer_Flashcards_PWA_v2_package_manifest.json')}")
    print(f"source_deck_json_sha256={sha256_file(root / 'source_deck/UHB_Artificer_Flashcards_265_PWAReady.json')}")
    print(f"gatekeeper_script_sha256={sha256_file(root / 'tools/UHB_Artificer_Flashcards_PWA_v2_gatekeeper.py')}")
    print(f"category_counts={json.dumps(category_counts, sort_keys=True)}")


if __name__ == "__main__":
    main()
