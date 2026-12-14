# Inquiry Desk / 問い合わせ仕分け

A small, offline prototype for Japanese quote-request email intake. It turns an exported batch of plain-text .eml messages into one spreadsheet-ready CSV and a Japanese reply draft per unique message. No keys, dependencies, account connections, or sending.

## Demo

Python 3.9+. From the project folder:

    python3 inquiry.py examples demo-output
    python3 -m unittest discover -s tests -v

Open demo-output/inquiries.csv (UTF-8 BOM). The draft column points to the individual JSON draft. The examples cover a complete request, missing fields, and conflicting quantities. All addresses and messages are fictional.

## Behavior and limits

- Parses explicitly labeled lines: 商品/商品名/品名, 数量/希望数量, 納期/希望納期; handles full-width numerals and colons.
- Missing/conflicting values go to human review. Even complete drafts always require approval. No promised prices, availability, delivery dates, automatic replies, or original-message forwarding.
- Identical files are deduplicated inside a run. Choose a fresh output directory every run. Drafts and CSV can contain real email data if you supply it; do not commit or upload those outputs.
- This is a rules-first demonstration, not an arbitrary-email classifier, an n8n import, or a production inbox service. HTML-only mail and unstructured requests will require manual review. Quoted plaintext is not reliably identifiable: use independently exported messages and verify every extracted value before use.
- Potential integration: put mailbox intake and spreadsheet writes around this core, with an approval step before any real send. The offline code intentionally performs none of those external actions.
