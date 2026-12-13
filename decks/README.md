# Shared decks

Study decks for notebauer's **Flashcards** add-on, one folder per deck. Download a deck from
[notebauer.com/library](https://notebauer.com/library.html#decks), unzip it into your vault, and its
folder shows up in Flashcards as a deck (subfolders are subdecks).

## The deck format

```
decks/<id>/
  deck.json
  <Deck Name>/            the folder that goes into a vault
    <Subdeck>/<Card>.md   ordinary notebauer cards
```

`deck.json`:

```json
{
  "format": 1,
  "id": "early-christianity",
  "name": "Early Christianity",
  "folder": "Early Christianity",
  "version": "1.0.0",
  "author": "notebauer",
  "license": "CC-BY-4.0",
  "language": "en",
  "description": "What the deck covers, in a sentence or two.",
  "cards": 63
}
```

Every card is a flashcard, written as in the app:

- **Question and answer:** the question, a line `%% back %%`, then the answer.
- **Both ways:** add `flashcard: reverse` to the frontmatter.
- **Cloze:** hide words with `{{c1::325}}`.

Give each card a `uid:` in its frontmatter (letters and digits). Review history follows the uid, so
learners keep their progress when you publish an updated deck.

The robot checks every deck: only `.md` cards inside the deck folder, each a real flashcard, no
scripts or embedded HTML, at most 32 KB a card, and a card count that matches `deck.json`.
Licences: CC0-1.0, CC-BY-4.0, CC-BY-SA-4.0 or MIT.
