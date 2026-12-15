# Automation Portfolio

Runnable, offline workflow demos for small businesses. All examples use fictional data.

## Quickstart: from inquiry emails to Japanese reply drafts

The demo starts with three fictional quote requests as `.eml` files and ends with a spreadsheet-ready CSV plus Japanese reply drafts for human review. It runs locally with **Python 3.9+** and the standard library. No API key, email account, or n8n installation is needed.

After cloning the repository, run these commands **from its root**:

```sh
python3 inquiry-desk/inquiry.py inquiry-desk/examples demo-intake
python3 jp-reply-drafts/reply_drafts.py demo-intake/inquiries.csv demo-intake/replies.json
```

On Windows, use `py -3` in place of `python3` if you installed the Python launcher. For another run, choose a new output directory and use it in both commands; the tools do not overwrite existing output paths.

Open `demo-intake/inquiries.csv` to inspect what was extracted, then compare `demo-intake/replies.json` with the [expected output](jp-reply-drafts/sample-output/day1-drafts.json):

| Fictional input | Expected reply route | What to check |
| --- | --- | --- |
| Complete request | `acknowledge` | Confirms receipt, not price, stock, or delivery. |
| Missing quantity and date | `clarify` | Asks for both missing fields. |
| Conflicting quantities | `clarify` | Asks for the intended quantity without picking a value. |

Every draft requires human approval; nothing is sent. The intake CSV does not preserve quantity units, so this pipeline cannot recover a conflict between units from that CSV. The reply tool can flag an explicitly supplied unit conflict for manual review, with no buyer-facing draft. These are offline prototypes for labeled plaintext inquiries, not a live inbox integration. Do not publish real emails or any output derived from them.

## Projects

- [Inquiry Desk / 問い合わせ仕分け](inquiry-desk/README.md): extracts fields from exported Japanese inquiries and writes a CSV plus review-only intake drafts.
- [Japanese Inquiry Reply Drafts / 問い合わせ返信の下書き](jp-reply-drafts/README.md): turns the CSV into Japanese acknowledgements, clarification drafts, or internal review notes.
