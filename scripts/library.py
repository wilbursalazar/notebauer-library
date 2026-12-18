#!/usr/bin/env python3
"""Checks every item in the notebauer Library and writes catalog.json.

    python3 scripts/library.py check            check everything (what the robot runs on submissions)
    python3 scripts/library.py check --changed  also list files a submission touches outside themes/ and decks/
    python3 scripts/library.py build            check, then write catalog.json
    python3 scripts/library.py zips <folder>    write each deck as <folder>/<id>.zip (for notebauer.com/download/decks/)

The theme rules are the same ones notebauer itself applies before installing
(Sources/Core/ThemeFile.swift in the app), so a theme that passes here installs there.
Uses only the Python standard library.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORMAT = 1
THEME_EXT = ".notebauer-theme"
LICENSES = ["CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0", "MIT"]
MAX_THEME_BYTES = 16_384  # without snippets; with them, up to 320 KB
MAX_THEME_WITH_SNIPPETS = 320 * 1024
ID_RE = re.compile(r"^[a-z][a-z0-9-]{1,39}$")
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
VERSION_RE = re.compile(r"^\d+\.\d+(\.\d+)?$")
REQUIRED_COLORS = ["background", "gradientEnd", "text", "accent", "onAccent"]
OPTIONAL_COLORS = ["sidebar", "heading", "symbols", "selection"]
THEME_KEYS = {"format", "id", "name", "author", "description", "version", "license", "appearance", "colors"}
# Optional: CSS snippets that travel with the theme and apply only while it is chosen.
OPTIONAL_THEME_KEYS = {"snippets"}
MAX_THEME_SNIPPETS = 6
MAX_SNIPPET_BYTES = 48 * 1024
WEB_LOAD = re.compile(r"@import|url\(\s*['\"]?\s*(https?:|//)", re.I)
BUILT_IN = ["notebauer", "oxford", "quartz", "ito", "new-york", "notebauer-night", "oxford-night", "quartz-night", "ito-night", "new-york-night"]  # shown as Notebauer, Moscow, Athens, Tokyo, New York
# Built-in themes, retired names notebauer maps to them, and words it uses itself.
RESERVED = set(BUILT_IN) | {
    "system", "paper", "light", "porcelain", "dawn", "cairo", "vellum", "pencil", "fog", "sage", "corinth", "cossack", "aizome", "terracotta", "lapis", "madder", "dark", "umbra", "midnight", "inkwell", "slate", "graphite", "ink-gold", "deep-teal", "umber-sky", "harbor", "charcoal", "vespers", "cairo-night", "lauds", "andromeda", "andromeda-night", "matutine", "vespertine", "rome", "rome-night", "tokyo", "tokyo-night",
}
ADDON_STATUSES = {"available", "in-development"}
# What a submission may add or change. Everything else is for the maintainer.
OPEN_PATHS = (re.compile(r"^themes/[^/]+\.notebauer-theme$"), re.compile(r"^decks/[a-z][a-z0-9-]{1,39}/"))


def luminance(value):
    def channel(byte):
        v = byte / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * channel((value >> 16) & 0xFF) + 0.7152 * channel((value >> 8) & 0xFF) + 0.0722 * channel(value & 0xFF)


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def hexvalue(text):
    return int(text[1:], 16) if isinstance(text, str) and HEX_RE.match(text) else None


def theme_problems(theme, reserved=RESERVED):
    """Everything wrong with a theme, in plain words (mirrors ThemeFile.problems in the app)."""
    found = []
    if not isinstance(theme, dict):
        return ["The file must be a JSON object."]
    unknown = set(theme) - THEME_KEYS - OPTIONAL_THEME_KEYS
    if unknown:
        found.append(f"Unknown fields: {', '.join(sorted(unknown))}.")
    for key in THEME_KEYS - {"colors", "format"}:
        if not isinstance(theme.get(key), str):
            found.append(f'"{key}" is missing or isn\'t text.')
    if found:
        return found
    if theme.get("format") != FORMAT:
        found.append(f"Format {theme.get('format')} isn't supported (use {FORMAT}).")
    tid = theme["id"]
    if not ID_RE.match(tid):
        found.append(f'The id "{tid}" must be 2–40 lowercase letters, digits or dashes, starting with a letter.')
    elif tid in reserved:
        found.append(f'The id "{tid}" belongs to a built-in theme; choose another.')
    name = theme["name"].strip()
    if not name or len(name) > 40:
        found.append("The name must be 1–40 characters.")
    if not theme["author"].strip() or len(theme["author"]) > 60:
        found.append("The author must be 1–60 characters.")
    if len(theme["description"]) > 200:
        found.append("The description must be at most 200 characters.")
    if not VERSION_RE.match(theme["version"]):
        found.append("The version must look like 1.0 or 1.0.0.")
    if theme["license"] not in LICENSES:
        found.append(f"The licence must be one of {', '.join(LICENSES)}.")
    appearance = theme["appearance"]
    if appearance not in ("light", "dark"):
        found.append('Appearance must be "light" or "dark".')

    snippets = theme.get("snippets", [])
    if not isinstance(snippets, list):
        found.append('"snippets" must be a list.')
        snippets = []
    if len(snippets) > MAX_THEME_SNIPPETS:
        found.append(f"A theme can carry at most {MAX_THEME_SNIPPETS} snippets.")
    seen = set()
    for index, snippet in enumerate(snippets, 1):
        if not isinstance(snippet, dict) or not isinstance(snippet.get("name"), str) or not isinstance(snippet.get("css"), str):
            found.append(f'Snippet {index} needs a "name" and "css".')
            continue
        if set(snippet) - {"name", "css", "description"}:
            found.append(f'Snippet "{snippet["name"]}" has unknown fields.')
        name = snippet["name"].strip()
        if not name or len(name) > 40:
            found.append("Each snippet needs a name of 1–40 characters.")
        elif name.lower() in seen:
            found.append(f'Two snippets are called "{name}".')
        seen.add(name.lower())
        if len(snippet["css"].encode()) > MAX_SNIPPET_BYTES:
            found.append(f'The snippet "{name}" is larger than 48 KB.')
        if WEB_LOAD.search(snippet["css"]):
            found.append(f'The snippet "{name}" loads something from the web; snippets must be self-contained.')
        if len(snippet.get("description", "")) > 200:
            found.append(f'The description of "{name}" must be at most 200 characters.')

    colors = theme.get("colors")
    if not isinstance(colors, dict):
        return found + ['"colors" is missing.']
    unknown = set(colors) - set(REQUIRED_COLORS) - set(OPTIONAL_COLORS)
    if unknown:
        found.append(f"Unknown colours: {', '.join(sorted(unknown))}.")
    for key in REQUIRED_COLORS:
        if key not in colors:
            found.append(f'The colour "{key}" is missing.')
    for key, value in colors.items():
        if key in REQUIRED_COLORS + OPTIONAL_COLORS and hexvalue(value) is None:
            found.append(f'{key} "{value}" must be a colour like #2F80ED.')
    values = {key: hexvalue(colors.get(key)) for key in REQUIRED_COLORS + OPTIONAL_COLORS}
    if any(values[key] is None for key in ["background", "text", "accent", "onAccent"]):
        return found
    bg, text, accent, on_accent = values["background"], values["text"], values["accent"], values["onAccent"]
    if contrast(text, bg) < 4.5:
        found.append(f"Text is too faint on the background (contrast {contrast(text, bg):.1f}, needs 4.5).")
    if contrast(accent, bg) < 3:
        found.append(f"The accent is too faint on the background (contrast {contrast(accent, bg):.1f}, needs 3).")
    if contrast(on_accent, accent) < 3:
        found.append(f"onAccent is too faint on the accent (contrast {contrast(on_accent, accent):.1f}, needs 3).")
    if values["heading"] is not None and contrast(values["heading"], bg) < 4.5:
        found.append("Headings are too faint on the background (needs contrast 4.5).")
    light = luminance(bg)
    if appearance == "light" and (bg == 0xFFFFFF or light < 0.4):
        found.append("A light theme's background must be light, and not pure white.")
    if appearance == "dark" and light > 0.2:
        found.append("A dark theme's background must be dark.")
    return found


def load_json(path, problems):
    try:
        size = path.stat().st_size
        text = path.read_text(encoding="utf-8") if size <= MAX_THEME_WITH_SNIPPETS else ""
        if size > MAX_THEME_BYTES and (size > MAX_THEME_WITH_SNIPPETS or '"snippets"' not in text):
            problems.append(f"{rel(path)}: the file is too large.")
            return None
        return json.loads(text)
    except (OSError, ValueError) as error:
        problems.append(f"{rel(path)}: not valid JSON ({error}).")
        return None


# A deck is content, never code: Markdown cards in one folder (the deck; subfolders are subdecks), plus deck.json.
DECK_KEYS = {"format", "id", "name", "folder", "version", "author", "license", "language", "description", "cards"}
MAX_DECK_CARDS = 5000
MAX_CARD_BYTES = 32 * 1024
FLASHCARD = re.compile(r"^[ \t]*%%[ \t]*back[ \t]*%%[ \t]*$|\{\{c\d+::", re.M)
UNSAFE_CARD = re.compile(r"<\s*(script|iframe|object|embed|style|link|meta)\b|javascript:|\bon[a-z]+\s*=", re.I)
SAFE_NAME = re.compile(r"^[^/\\:*?\"<>|\x00-\x1f.][^/\\:*?\"<>|\x00-\x1f]{0,99}$")


def deck_problems(folder):
    where = rel(folder)
    meta_path = folder / "deck.json"
    if not meta_path.is_file():
        return [f"{where}: needs a deck.json."]
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return [f"{where}/deck.json: not valid JSON ({error})."]
    found = []
    if not isinstance(meta, dict) or set(meta) != DECK_KEYS:
        return [f"{where}/deck.json: needs exactly these keys: {', '.join(sorted(DECK_KEYS))}."]
    if meta["format"] != 1:
        found.append("format must be 1.")
    if meta["id"] != folder.name or not ID_RE.match(str(meta["id"])):
        found.append("id must be lowercase letters, digits and dashes, and match the folder name.")
    for key in ("name", "folder", "author", "description", "language"):
        if not isinstance(meta[key], str) or not meta[key].strip() or len(meta[key]) > (600 if key == "description" else 80):
            found.append(f"{key} must be a short text.")
    if isinstance(meta["folder"], str) and not SAFE_NAME.match(meta["folder"]):
        found.append("folder must be a plain folder name.")
    if not isinstance(meta["version"], str) or not VERSION_RE.match(meta["version"]):
        found.append("version must look like 1.0.0.")
    if meta["license"] not in LICENSES:
        found.append(f"The licence must be one of {', '.join(LICENSES)}.")
    entries = [p for p in folder.rglob("*") if p.is_file() and p.name != ".DS_Store"]
    cards = 0
    for path in entries:
        inside = path.relative_to(folder)
        if path == meta_path:
            continue
        if inside.parts[0] != meta.get("folder") or path.suffix != ".md":
            found.append(f"{inside.as_posix()}: only .md cards, inside the folder {meta.get('folder')!r}.")
            continue
        if not all(SAFE_NAME.match(part) for part in inside.parts):
            found.append(f"{inside.as_posix()}: use plain file and folder names.")
        if path.stat().st_size > MAX_CARD_BYTES:
            found.append(f"{inside.as_posix()}: a card can be at most 32 KB.")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            found.append(f"{inside.as_posix()}: must be UTF-8 text.")
            continue
        if UNSAFE_CARD.search(text):
            found.append(f"{inside.as_posix()}: cards can't contain scripts, embeds or HTML event handlers.")
        if not FLASHCARD.search(text):
            found.append(f"{inside.as_posix()}: not a flashcard (needs a %% back %% line or a {{{{c1::…}}}} cloze).")
        cards += 1
    if not cards or cards > MAX_DECK_CARDS:
        found.append(f"a deck needs 1 to {MAX_DECK_CARDS} cards.")
    elif meta["cards"] != cards:
        found.append(f"deck.json says {meta['cards']} cards but the folder has {cards}.")
    return [f"{where}: {problem}" for problem in found]


def write_deck_zips(target):
    """One zip per deck holding its card folder, with fixed timestamps so rebuilding gives the same bytes."""
    import zipfile
    target.mkdir(parents=True, exist_ok=True)
    for folder in sorted(p for p in (ROOT / "decks").glob("*") if p.is_dir()):
        meta = json.loads((folder / "deck.json").read_text(encoding="utf-8"))
        out = target / f"{meta['id']}.zip"
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted((folder / meta["folder"]).rglob("*.md")):
                info = zipfile.ZipInfo(path.relative_to(folder).as_posix(), date_time=(2026, 1, 1, 0, 0, 0))
                info.external_attr = 0o644 << 16
                archive.writestr(info, path.read_bytes(), zipfile.ZIP_DEFLATED)
        print("Wrote", out)


def rel(path):
    return path.relative_to(ROOT).as_posix()


def collect():
    """Reads and checks every item. Returns (catalog, problems)."""
    problems = []
    themes, seen = [], {}
    for folder, built_in in ((ROOT / "themes" / "built-in", True), (ROOT / "themes", False)):
        for path in sorted(folder.glob("*")):
            if path.is_dir():
                if not (folder.name == "themes" and path.name == "built-in"):
                    problems.append(f"{rel(path)}: themes go directly in themes/, as one file each.")
                continue
            if path.name.startswith(".") or path.name == "README.md":
                continue
            if path.suffix != THEME_EXT:
                problems.append(f"{rel(path)}: only {THEME_EXT} files belong in themes/.")
                continue
            theme = load_json(path, problems)
            if theme is None:
                continue
            found = theme_problems(theme, reserved=RESERVED - set(BUILT_IN) if built_in else RESERVED)
            if built_in and theme.get("id") not in BUILT_IN:
                found.append("Only notebauer's own themes belong in themes/built-in/.")
            if isinstance(theme, dict) and theme.get("id") and path.stem != theme.get("id"):
                found.append(f'The file must be named "{theme.get("id")}{THEME_EXT}" to match its id.')
            if isinstance(theme, dict) and theme.get("id") in seen:
                found.append(f'The id "{theme["id"]}" is already used by {seen[theme["id"]]}.')
            problems += [f"{rel(path)}: {p}" for p in found]
            if not found:
                seen[theme["id"]] = rel(path)
                themes.append({"theme": theme, "file": rel(path), "builtIn": built_in})
    # Built-in themes first in notebauer's order, then everyone's, by name.
    themes.sort(key=lambda e: (not e["builtIn"], BUILT_IN.index(e["theme"]["id"]) if e["builtIn"] else 0,
                               e["theme"]["name"].lower()))

    addons = []
    for path in sorted(p for p in (ROOT / "addons").glob("*.json") if p.name != "catalog.json"):
        addon = load_json(path, problems)
        if not isinstance(addon, dict):
            continue
        found = []
        for key in ("id", "name", "summary", "status"):
            if not isinstance(addon.get(key), str) or not addon[key].strip():
                found.append(f'"{key}" is missing.')
        if addon.get("status") not in ADDON_STATUSES:
            found.append(f"status must be one of {', '.join(sorted(ADDON_STATUSES))}.")
        if isinstance(addon.get("id"), str) and path.stem != addon["id"]:
            found.append("The file name must match the id.")
        problems += [f"{rel(path)}: {p}" for p in found]
        if not found:
            addons.append({k: addon.get(k) for k in ("id", "name", "summary", "details", "status", "minimumVersion")})

    community, releases = community_addons(problems)

    decks = []
    for folder in sorted(p for p in (ROOT / "decks").glob("*") if p.is_dir()):
        found = deck_problems(folder)
        problems += found
        if not found:
            meta = json.loads((folder / "deck.json").read_text(encoding="utf-8"))
            decks.append({k: meta[k] for k in ("id", "name", "folder", "author", "license", "version", "description", "cards")}
                         | {"download": f"https://notebauer.com/download/decks/{meta['id']}.zip"})

    catalog = {"format": FORMAT, "themes": themes, "addons": addons, "community": community, "decks": decks}
    return catalog, problems, releases


ADDON_ID_RE = re.compile(r"^[a-z][a-z0-9-]{0,47}$")
ADDON_VERSION_RE = re.compile(r"^\d{1,8}\.\d{1,8}\.\d{1,8}$")
MAX_ADDON_CODE = 2 * 1024 * 1024  # notebauer's own limit (packages/core/src/addons.ts)
FILE_ACTIONS = {"openCsv", "saveCsv", "openXlsx", "saveXlsx", "openDocument", "saveDocument"}


def community_addons(problems):
    """Community add-ons: addons/<id>/manifest.json + main.js (+ README.md). The app installs them from
    addons/catalog.json and checks each main.js against its sha256 before writing it to the vault."""
    import hashlib
    listing, releases = [], []
    for folder in sorted(p for p in (ROOT / "addons").glob("*") if p.is_dir()):
        found = []
        manifest = load_json(folder / "manifest.json", problems) if (folder / "manifest.json").exists() else None
        if not isinstance(manifest, dict):
            problems.append(f"{rel(folder)}: needs a manifest.json object.")
            continue
        code_path = folder / "main.js"
        code = code_path.read_bytes() if code_path.exists() else b""
        if not code.strip():
            found.append("main.js is missing or empty.")
        elif len(code) > MAX_ADDON_CODE:
            found.append("main.js is larger than 2 MB.")
        if not isinstance(manifest.get("id"), str) or not ADDON_ID_RE.match(manifest["id"]):
            found.append("The id must be lower-case letters, digits and hyphens.")
        elif manifest["id"] != folder.name:
            found.append("The folder name must match the id.")
        for key in ("name", "description"):
            if not isinstance(manifest.get(key), str) or not manifest[key].strip():
                found.append(f'"{key}" is missing.')
        if not isinstance(manifest.get("version"), str) or not ADDON_VERSION_RE.match(manifest["version"]):
            found.append("The version must look like 1.0.0.")
        if manifest.get("apiVersion") not in (1, 2):
            found.append("apiVersion must be 1 or 2.")
        permissions = manifest.get("permissions", {})
        if not isinstance(permissions, dict):
            found.append("permissions must be an object.")
        elif not set(permissions.get("files", [])) <= FILE_ACTIONS:
            found.append("Unknown file permission.")
        if any(p.is_dir() for p in folder.iterdir()):
            found.append("An add-on folder holds files only (manifest.json, main.js, README.md).")
        problems += [f"{rel(folder)}: {p}" for p in found]
        if found:
            continue
        digest = hashlib.sha256(code).hexdigest()
        releases.append({"manifest": manifest, "sha256": digest})
        listing.append({
            "id": manifest["id"], "name": manifest["name"], "version": manifest["version"],
            "description": manifest["description"], "apiVersion": manifest["apiVersion"],
            "permissions": permissions, "sha256": digest,
            "readme": rel(folder / "README.md") if (folder / "README.md").exists() else None,
        })
    listing.sort(key=lambda e: e["name"].lower())
    releases.sort(key=lambda e: e["manifest"]["name"].lower())
    return listing, releases


def changed_outside_open_paths():
    """Files a submission changes that only the maintainer should change."""
    try:
        base = subprocess.run(["git", "merge-base", "HEAD", "origin/main"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        names = subprocess.run(["git", "diff", "--name-only", base, "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    except (OSError, subprocess.CalledProcessError):
        return []
    return [n for n in names if not any(p.match(n) for p in OPEN_PATHS)]


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else "check"
    catalog, problems, releases = collect()
    if "--changed" in sys.argv:
        outside = changed_outside_open_paths()
        if outside:
            print("⚠ This submission changes files outside themes/ and decks/. Only the maintainer should merge it after a careful look:")
            for name in outside:
                print("   ", name)
            if "--strict" in sys.argv:
                problems.append("Submissions may only add or change files in themes/ or decks/.")
    if problems:
        print("✗ The Library check found problems:\n")
        for problem in problems:
            print("  •", problem)
        sys.exit(1)
    print(f"✓ {len(catalog['themes'])} themes, {len(catalog['addons'])} official and {len(catalog['community'])} community add-ons, {len(catalog['decks'])} decks pass the checks.")
    if command == "zips":
        if len(sys.argv) < 3:
            sys.exit("Say where: python3 scripts/library.py zips <folder>")
        write_deck_zips(Path(sys.argv[2]))
        return
    if command == "build":
        old = None
        target = ROOT / "catalog.json"
        if target.exists():
            old = json.loads(target.read_text(encoding="utf-8"))
        if old and {k: v for k, v in old.items() if k != "updated"} == catalog:
            catalog["updated"] = old.get("updated")
        else:
            import datetime
            catalog["updated"] = datetime.date.today().isoformat()
        ordered = {"format": catalog["format"], "updated": catalog["updated"], "themes": catalog["themes"],
                   "addons": catalog["addons"], "community": catalog["community"], "decks": catalog["decks"]}
        target.write_text(json.dumps(ordered, indent=2, ensure_ascii=False, sort_keys=False) + "\n", encoding="utf-8")
        # What the app installs from: manifests and checksums only (packages/core/src/addon-catalog.ts).
        (ROOT / "addons" / "catalog.json").write_text(
            json.dumps({"format": 1, "addons": releases}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("Wrote catalog.json and addons/catalog.json")


if __name__ == "__main__":
    main()
