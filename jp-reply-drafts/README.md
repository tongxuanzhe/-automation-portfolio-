# Japanese Inquiry Reply Drafts / 問い合わせ返信の下書き

Offline, review-only Japanese drafts for a merchant's quote inbox. Give it Day 1 Inquiry Desk's `inquiries.csv` or the fictional example below. It never sends email, needs only Python 3.9+ and makes no network requests.

    python3 reply_drafts.py examples/fictional.csv drafts.json
    python3 -m unittest discover -s tests -v

The output path must not already exist. The output is a JSON list, in input order. The record number starts at 2 (the first logical record after the header), even with embedded line breaks. Every item requires human approval.

## Routes

- **acknowledge:** acknowledge the request without repeating or accepting the buyer's price, stock, quantity, or requested date.
- **clarify:** ask only for the fields needing clarification. A blank quantity flagged by Day 1 could be missing or contradictory; the reply asks for the intended quantity without choosing a value.
- **manual_review:** unresolved upstream state, malformed quantity, or explicit unit disagreement; output contains an internal review note and no buyer-facing draft.

The required headers are `product,quantity,due,status,missing`; recognized intake states are `draft_ready` and `review`. Optional columns `quantity_unit` and `quantity_unit_alternative` preserve units for richer CSV producers. Day 1 currently discards units; `30` stays unit-unknown, and a unit conflict cannot be recovered from that CSV alone. Direct interoperability is demonstrated with `examples/day1-export.csv`, a fresh export of Day 1's fictional messages. There is no new raw-mail parser or n8n integration here.

The tool does not echo customer-supplied content into reply text. Inputs and output remain local; do not commit real intake data or outputs derived from it. Examples are fictional.
