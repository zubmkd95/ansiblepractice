"""Ansible filters for the PoE stats playbook (Aruba 2930M).

poe_totals  - read the PoE numbers from 'show power-over-ethernet' output
poe_collect - turn every switch's result into CSV rows and a skipped list
poe_csv     - turn the rows into CSV text
"""
import csv
import io
import re

# CSV column -> label on the switch (see SPEC.md, Must do 2)
LABELS = [
    ("used_w", "Total Power Reserved"),
    ("available_w", "Total Remaining Power"),
    ("max_w", "Total Available Power"),
]

COLUMNS = ["switch", "ip", "used_w", "available_w", "max_w"]


def poe_totals(text):
    """Return {'used_w', 'available_w', 'max_w'} in watts, or {} if any is missing."""
    totals = {}
    count = len(LABELS)
    i = 0
    while i < count:
        key, label = LABELS[i]
        # e.g. "  Total Power Reserved   :  312 W" -> 312 (anything after "W" is ignored)
        match = re.search(r"^\s*" + re.escape(label) + r"\s*:\s*(\d+)\s*W",
                          text or "", re.MULTILINE)
        if not match:
            return {}
        totals[key] = int(match.group(1))
        i = i + 1
    return totals


def skip_reason(result):
    """Why a switch's result can't be used, or '' if it can."""
    if not result or result.get("unreachable"):
        return "unreachable"
    if result.get("failed"):
        message = str(result.get("msg", "")).lower()
        # non-PoE models answer "Invalid input", which the Aruba plugin treats as an error
        if "invalid input" in message:
            return "no PoE output"
        if "host key" in message:
            return "host key changed"
        if "authentication" in message:
            return "login failed"
        return "unreachable"
    if not poe_totals(result.get("stdout", "")):
        return "no PoE output"
    return ""


def poe_collect(results):
    """results: list of {'switch', 'ip', 'result'} -> {'rows': [...], 'skipped': [...]}"""
    rows = []
    skipped = []
    count = len(results)
    i = 0
    while i < count:
        item = results[i]
        reason = skip_reason(item.get("result"))
        if reason:
            skipped.append({"switch": item["switch"], "reason": reason})
        else:
            row = {"switch": item["switch"], "ip": item["ip"]}
            row.update(poe_totals(item["result"]["stdout"]))
            rows.append(row)
        i = i + 1
    return {"rows": rows, "skipped": skipped}


def poe_csv(rows):
    """Header line plus one line per row."""
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    count = len(rows)
    i = 0
    while i < count:
        writer.writerow(rows[i])
        i = i + 1
    return out.getvalue()


class FilterModule(object):
    def filters(self):
        return {
            "poe_totals": poe_totals,
            "poe_collect": poe_collect,
            "poe_csv": poe_csv,
        }
