# Notion / Excel

For **Import a Notion page**, supply the link or page ID and grant your connection access. CSV and Excel commands work without a Notion account. Choose the worksheet to import or a table to export.

## Multiline cells in 1.3

Notebauer 1.0.11 displays cell line breaks in the editor and in print. Import converts line breaks to Markdown `<br>` tags, and export restores newlines inside each field. Literal HTML and Markdown from a spreadsheet remain escaped. CSV protects formula-like values with a leading apostrophe, including text starting with a minus sign. Use Excel for exact leading list markers.

Run `node --test packages/core/src/addons.test.ts apps/desktop/addon-csv.test.cjs apps/desktop/addon-xlsx.test.cjs` in the app checkout with this Library's add-ons available under `addons/`.
