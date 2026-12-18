"""Summarize one local, uncompressed DMARC XML report. No network or DNS."""

import argparse
from collections import Counter
import ipaddress
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET


LIMIT = 4 * 1024 * 1024
NAMESPACE = "{urn:ietf:params:xml:ns:dmarc-2.0}"


def summarize(raw, show_sources=False):
    if len(raw) > LIMIT:
        raise ValueError("Report exceeds the 4 MiB limit.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeError:
        raise ValueError("Expected uncompressed UTF-8 XML.") from None
    if "\x00" in text or re.search(r"<!\s*(DOCTYPE|ENTITY)", text, re.I):
        raise ValueError("Binary input, DTDs and entity declarations are not supported.")
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        raise ValueError("Malformed XML.") from None
    if root.tag not in ("feedback", NAMESPACE + "feedback"):
        raise ValueError("Expected a supported DMARC feedback document.")
    prefix = root.tag[:-len("feedback")]

    def one(parent, key):
        matches = parent.findall(prefix + key)
        if len(matches) != 1:
            raise ValueError(f"Expected exactly one {key} per parent.")
        return matches[0]

    def field(parent, key):
        node = one(parent, key)
        if len(node) or not (node.text or "").strip():
            raise ValueError(f"Invalid {key}.")
        return node.text.strip()

    records = root.findall(prefix + "record")
    if not records or len(records) > 10000:
        raise ValueError("Expected 1 to 10000 report records.")
    if any(n.tag.split("}")[-1] == "record" and n.tag != prefix + "record" for n in root):
        raise ValueError("Mixed record namespaces.")
    aligned = Counter(both=0, dkim_only=0, spf_only=0, neither=0)
    dispositions = Counter()
    sources = {}
    for record in records:
        row = one(record, "row")
        count = field(row, "count")
        if not re.fullmatch(r"[0-9]{1,15}", count) or int(count) == 0:
            raise ValueError("Invalid message count.")
        count = int(count)
        address = field(row, "source_ip")
        try:
            if "%" in address:
                raise ValueError
            source = str(ipaddress.ip_address(address))
        except ValueError:
            raise ValueError("Invalid source IP.") from None
        policy = one(row, "policy_evaluated")
        dkim, spf = (field(policy, key) for key in ("dkim", "spf"))
        if {dkim, spf} - {"pass", "fail"}:
            raise ValueError("Expected aligned pass/fail results.")
        action = field(policy, "disposition")
        if action not in ("pass", "none", "quarantine", "reject"):
            raise ValueError("Unsupported disposition.")
        bucket = {("pass", "pass"): "both", ("pass", "fail"): "dkim_only",
                  ("fail", "pass"): "spf_only", ("fail", "fail"): "neither"}[dkim, spf]
        aligned[bucket] += count
        dispositions[action] += count
        group = sources.setdefault(source, Counter(messages=0, neither=0))
        group["messages"] += count
        if bucket == "neither":
            group["neither"] += count

    total = sum(aligned.values())
    passed = total - aligned["neither"]
    result = {
        "records": len(records), "messages": total, "unique_sources": len(sources),
        "aligned_messages": passed, "aligned_percent": round(100 * passed / total, 2),
        "alignment": dict(aligned), "reported_disposition": dict(dispositions),
    }
    if show_sources:
        result["sources"] = {ip: dict(values) for ip, values in sources.items()}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--show-sources", action="store_true", help="Include IP addresses in private output")
    args = parser.parse_args()
    if not args.report.is_file():
        parser.error("Expected a regular local file.")
    try:
        with args.report.open("rb") as stream:
            result = summarize(stream.read(LIMIT + 1), args.show_sources)
    except OSError:
        parser.error("Could not read the file.")
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
