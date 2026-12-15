"""Offline Japanese quotation-inquiry replies; output is never sent."""

import argparse
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

REQUIRED = ("product", "quantity", "due", "status", "missing")
LABEL = {"product": "商品名または型番", "quantity": "ご希望の数量", "due": "ご希望の納期"}
UNITS = {"個", "箱", "セット", "本", "枚", "台", "袋", "点", "組", "冊", "ケース"}
ACK = (
    "お問い合わせありがとうございます。\n"
    "ご希望内容を承りました。価格・在庫・納期は確認のうえ、改めてご案内いたします。"
)


def fold(text):
    return unicodedata.normalize("NFKC", text).strip()


def make_draft(row, row_number):
    missing = {key for key in REQUIRED[:3] if not fold(row.get(key, ""))}
    declared = {x.strip() for x in row["missing"].split(",") if x.strip()}
    missing.update(declared.intersection(LABEL))
    status = fold(row["status"])
    raw_quantity = fold(row["quantity"])
    parsed = re.fullmatch(r"([0-9]{1,32})\s*([^0-9\s]+)?", raw_quantity)
    numerically_valid = parsed is not None and any(c != "0" for c in parsed[1])
    inline = parsed[2] if numerically_valid else None
    units = {fold(row.get(key, "")) for key in ("quantity_unit", "quantity_unit_alternative")}
    units.discard("")
    if inline:
        units.add(inline)

    result = {
        "source_row": row_number,
        "approval_required": True,
        "quantity_unit": next(iter(units)) if numerically_valid and len(units) == 1 and units <= UNITS else None,
        "reason_codes": [],
        "subject": None,
        "body": None,
        "review_note": None,
    }
    reasons = result["reason_codes"]
    if len(units) > 1:
        reasons.append("conflicting_quantity_units")
    if units - UNITS:
        reasons.append("unrecognized_quantity_unit")
    if raw_quantity and not numerically_valid:
        reasons.append("invalid_or_conflicting_quantity")
    if status not in {"draft_ready", "review"} or declared - LABEL.keys():
        reasons.append("unrecognized_intake_state")
    if status == "review" and not missing and not reasons:
        reasons.append("unresolved_upstream_review")

    if reasons:
        result["route"] = "manual_review"
        if "conflicting_quantity_units" in reasons:
            result["review_note"] = "数量の単位が一致しません。お客様にご希望の単位をご確認ください。"
        else:
            result["review_note"] = "入力内容を確認し、不明点を解消してから返信案を作成してください。"
        return result

    result["subject"] = "お問い合わせの件"
    if missing:
        result["route"] = "clarify"
        reasons.extend("needs_" + f for f in LABEL if f in missing)
        fields = "、".join(LABEL[f] for f in LABEL if f in missing)
        result["body"] = f"お問い合わせありがとうございます。\n恐れ入りますが、{fields}をお知らせいただけますか。"
    else:
        result["route"] = "acknowledge"
        result["body"] = ACK
    return result


def read_drafts(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, strict=True)
        header = reader.fieldnames or []
        if len(set(header)) != len(header) or not set(REQUIRED).issubset(header):
            raise ValueError("CSV needs unique headers: " + ", ".join(REQUIRED))
        results = []
        for number, row in enumerate(reader, start=2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Wrong number of cells in CSV record {number}")
            results.append(make_draft(row, number))
        return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_csv", type=Path)
    parser.add_argument("output_json", type=Path, help="a new output file, never overwritten")
    args = parser.parse_args(argv)
    try:
        results = read_drafts(args.input_csv)
        payload = json.dumps(results, ensure_ascii=False, indent=2) + "\n"
        with args.output_json.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"Reply drafts: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
