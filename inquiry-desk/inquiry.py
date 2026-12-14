"""Offline Japanese inquiry intake. Never sends email."""
import argparse
import csv
import hashlib
import json
import re
import unicodedata
from email import policy
from email.parser import BytesParser
from pathlib import Path

PATTERNS = {
    "product": r"^(?:商品(?:名)?|品名)\s*:\s*(.+)$",
    "quantity": r"^(?:希望)?数量\s*:\s*([\d,]+)\s*(?:個|点|台|件|箱|セット)?\s*$",
    "due": r"^(?:希望)?納期\s*:\s*(.+)$",
}


def take(pattern, source):
    values = {x.strip() for x in re.findall(pattern, source, re.MULTILINE)}
    return values.pop() if len(values) == 1 else ""


def extract(raw):
    msg = BytesParser(policy=policy.default).parsebytes(raw)
    part = msg.get_body(preferencelist=("plain",))
    body = unicodedata.normalize("NFKC", part.get_content()) if part else ""
    fields = {key: take(pattern, body) for key, pattern in PATTERNS.items()}
    if fields["quantity"]:
        digits = fields["quantity"].replace(",", "").lstrip("0")
        fields["quantity"] = digits if len(digits) <= 12 else ""
    review = [k for k, v in fields.items() if not v]
    from_field = msg["From"]
    sender = from_field.addresses[0].addr_spec if from_field and len(from_field.addresses) == 1 else ""
    if not sender:
        review.append("sender")
    return dict(sender=sender, subject=str(msg.get("Subject", "")), **fields,
                status="review" if review else "draft_ready", missing=review)


def draft(row):
    lines = ["お問い合わせいただき、ありがとうございます。"]
    labels = {"product": "商品名", "quantity": "数量", "due": "ご希望の納期"}
    for key, label in labels.items():
        if row[key]:
            lines.append(f"{label}：{row[key]}")
    missing = [labels[k] for k in labels if not row[k]]
    if missing:
        lines.append("恐れ入りますが、" + "・".join(missing) + "をお知らせいただけますか。")
    lines.append("内容を確認のうえ、改めてご案内いたします。")
    return {
        "review_required": True, "sent": False, "to": row["sender"],
        "subject": "Re: " + row["subject"], "body": "\n\n".join(lines) + "\n",
    }


def spreadsheet_cell(value):
    if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value


def batch(source, out):
    rows = []
    seen = set()
    out.mkdir(parents=True, exist_ok=False)
    drafts = out / "drafts"
    drafts.mkdir()
    for path in sorted(source.glob("*.eml")):
        raw = path.read_bytes()
        uid = hashlib.sha256(raw).hexdigest()
        if uid in seen:
            continue
        seen.add(uid)
        try:
            row = extract(raw)
        except (LookupError, UnicodeError, ValueError) as exc:
            rows.append(dict(file=path.name, status="parse_error", missing=type(exc).__name__))
            continue
        payload = draft(row)
        (drafts / f"{uid[:16]}.json").write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        rows.append(dict(file=path.name, draft=f"drafts/{uid[:16]}.json", **row,
                         ) | {"missing": ",".join(row["missing"])})
    with (out / "inquiries.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=("file","sender","subject","product","quantity","due","status","missing","draft"))
        writer.writeheader()
        for row in rows:
            writer.writerow({key: spreadsheet_cell(str(val)) for key, val in row.items()})
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path, help="A new output directory")
    args = parser.parse_args()
    if not args.input.is_dir():
        parser.error("input must be a directory")
    if args.output.exists():
        parser.error("output directory already exists; choose a new one")
    print(f"{len(batch(args.input, args.output))} unique messages processed; no email sent.")
