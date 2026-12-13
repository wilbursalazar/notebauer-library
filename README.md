# notebauer Library

Free, open themes, add-ons and study decks for [notebauer](https://notebauer.com), the Zettelkasten app
for paper and screen. Browse them at **[notebauer.com/library](https://notebauer.com/library.html)** or in
notebauer's **Settings ▸ Themes** and **Settings ▸ Add-ons**.

Everything here is free. Anyone can contribute, and every item and every change is public.

## What's here

| Folder | What | Who adds them |
| --- | --- | --- |
| `themes/` | Colour themes, one `.notebauer-theme` file each | Anyone |
| `themes/built-in/` | The themes that come with notebauer | notebauer |
| `addons/` | Official add-ons: features inside notebauer, off until you switch them on | notebauer |
| `addons/<id>/` | Community add-ons: a `manifest.json`, a `main.js` and a README each. notebauer installs them from **Settings ▸ Add-ons** and checks every `main.js` against the checksum in `addons/catalog.json` | Maintainer |
| `snippets/` | CSS snippets to copy into your vault's `Notebauer/Snippets` folder (the snippets that come with the built-in themes; a theme file can carry its snippets in a `snippets` list, so they install and switch with the theme) | Maintainer |
| `decks/` | Shared study decks for the Flashcards add-on: a folder of cards and a `deck.json` each ([format](decks/README.md)) | Anyone |
| `catalog.json` | The list notebauer and the website read; rebuilt automatically | The robot |

Themes and decks are content, never code: a theme is colours and words. notebauer checks each file
again before installing it. Community add-ons are code, so only the maintainer adds them; they run in
a sandbox inside notebauer with no network or files except what their manifest declares and you allow.

## Share a theme

1. **Make it.** Use [Theme Maker](https://notebauer.com/theme-maker.html) on notebauer.com, or in notebauer
   choose **Settings ▸ Themes ▸ Export Current Theme…** and edit the file.
2. **Submit it.** Theme Maker's **Submit to the Library** button opens GitHub with your file filled in.
   You need a free GitHub account. GitHub makes your own copy of the Library and opens a
   *pull request*, a proposal to add your file.
3. **The robot checks it** within a minute: the format, readable contrast, a free licence, a unique id.
   If something's wrong, it says what in plain words, and you can fix it in the same pull request.
4. **A person reviews and merges it.** Then it appears on notebauer.com and in the app.

### The theme file

```json
{
  "format": 1,
  "id": "olive-paper",
  "name": "Olive Paper",
  "author": "Your name",
  "description": "Warm paper with olive links",
  "version": "1.0.0",
  "license": "CC-BY-4.0",
  "appearance": "light",
  "colors": {
    "background": "#F3F0E6",
    "gradientEnd": "#ECE7DA",
    "text": "#2E2D22",
    "accent": "#5F6A1E",
    "onAccent": "#F7F5EE",
    "sidebar": "#E9E4D6",
    "heading": "#26251B",
    "symbols": "#9A9584",
    "selection": "#DDE2C6"
  }
}
```

- **id**: 2–40 lowercase letters, digits or dashes. The file must be named `<id>.notebauer-theme`.
- **license**: one of `CC0-1.0`, `CC-BY-4.0`, `CC-BY-SA-4.0`, `MIT`.
- **Colours**: `background` eases into `gradientEnd`; `accent` is links and buttons; `onAccent` is text on
  the accent. `sidebar`, `heading`, `symbols` (Markdown marks on the line you're editing) and
  `selection` are optional.
- **Readability**: text needs contrast 4.5 against the background, the accent 3, onAccent 3 against the
  accent. Light themes can't be pure white; dark themes must be dark.
- To update your theme, raise its `version` and submit the changed file.

## For the maintainer

- `python3 scripts/library.py check` checks everything; `build` also rewrites `catalog.json` and `addons/catalog.json`
  (the **Publish** workflow does that after every merge).
- Merge a submission only when **Files changed** are inside `themes/` or `decks/`. The **Check** robot
  warns when they aren't.
- Problems with an item are reported as [issues](../../issues/new?template=report.md).

## Licences

The scripts are MIT licensed. Each item carries its own licence, named in its file.
