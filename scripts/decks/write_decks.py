"""Write the two study decks into the Library repo: decks/<id>/deck.json and decks/<id>/<Deck name>/…/*.md."""
import hashlib, json, pathlib, shutil, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import canon, councils, early_christianity

LIBRARY = pathlib.Path(__file__).resolve().parents[2] / "decks"


def uid(deck_id, path):
    # Stable across rebuilds, so a learner's review history (kept by uid) survives an updated pack.
    digest = hashlib.sha256(f"{deck_id}/{path}".encode()).hexdigest()
    return "d" + digest[:9]


def card(deck_id, path, front, back, reverse=False):
    lines = ["---", f"uid: {uid(deck_id, path)}"]
    if reverse:
        lines.append("flashcard: reverse")
    lines.append("---")
    text = "\n".join(lines) + "\n" + front.strip() + "\n"
    if back:
        text += "\n%% back %%\n\n" + back.strip() + "\n"
    return text


def write(deck_id, meta, files):
    root = LIBRARY / deck_id
    if root.exists():
        shutil.rmtree(root)
    for rel, text in files.items():
        target = root / meta["folder"] / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    (root / "deck.json").write_text(json.dumps({**meta, "cards": len(files)}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(deck_id, len(files), "cards")


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def main():
    # Early Christianity
    files = {}
    for subdeck, title, question, answer in early_christianity.CARDS:
        rel = f"{subdeck}/{title}.md"
        assert rel not in files, rel
        files[rel] = card("early-christianity", rel, question, answer)
    write("early-christianity", {
        "format": 1, "id": "early-christianity", "name": "Early Christianity", "folder": "Early Christianity",
        "version": "1.0.0", "author": "notebauer", "license": "CC-BY-4.0", "language": "en",
        "description": "From the apostles to the Council of Chalcedon (451): the Fathers, the first four councils, "
                       "the heresies they answered, the persecutions, the early writings, and the key dates.",
    }, files)

    # The 73-book canon
    assert len(canon.BOOKS) == 73, len(canon.BOOKS)
    assert sum(1 for b in canon.BOOKS if b[1] == "Old Testament") == 46
    files = {}
    for number, (folder, testament, section, book, summary) in enumerate(canon.BOOKS, 1):
        rel = f"{folder}/{number:02d} {book}.md"
        back = f"{testament} · {section} · the {ordinal(number)} of the 73 books\n\n{summary}"
        files[rel] = card("catholic-canon", rel, f"**{book}**", back, reverse=True)
    for title, question, answer in canon.ABOUT:
        rel = f"About the Canon/{title}.md"
        files[rel] = card("catholic-canon", rel, question, answer)
    write("catholic-canon", {
        "format": 1, "id": "catholic-canon", "name": "The 73-Book Canon", "folder": "The 73-Book Canon",
        "version": "1.0.0", "author": "notebauer", "license": "CC-BY-4.0", "language": "en",
        "description": "Every book of the Catholic Bible in order, both ways: name to place and contents, contents to name. "
                       "Plus how the canon was received, from the Septuagint and Athanasius to Hippo, Florence and Trent.",
    }, files)

    # The 21 ecumenical councils
    assert len(councils.COUNCILS) == 21
    files = {}
    for number, (folder, name, dates, popes, summary) in enumerate(councils.COUNCILS, 1):
        rel = f"{folder}/{number:02d} {name}.md"
        back = f"The {ordinal(number)} ecumenical council · {dates} · {popes}\n\n{summary}"
        files[rel] = card("ecumenical-councils", rel, f"**{name}**", back, reverse=True)
    for title, question, answer in councils.ABOUT:
        rel = f"About the Councils/{title}.md"
        files[rel] = card("ecumenical-councils", rel, question, answer)
    write("ecumenical-councils", {
        "format": 1, "id": "ecumenical-councils", "name": "The 21 Ecumenical Councils", "folder": "The 21 Ecumenical Councils",
        "version": "1.0.0", "author": "notebauer", "license": "CC-BY-4.0", "language": "en",
        "description": "Every ecumenical council the Catholic Church counts, Nicaea (325) to Vatican II (1965), both ways: "
                       "name to number, date, pope and what it decided, and back again.",
    }, files)


main()
