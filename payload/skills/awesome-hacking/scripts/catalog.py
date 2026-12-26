#!/usr/bin/env python3
"""Search the bundled upstream resource catalogue without network or dependencies."""
import argparse
import json
from pathlib import Path
import re

ALIASES = {
    "اندروید": "android", "apk": "android", "اپلیکیشن": "appsec",
    "مهندسی معکوس": "revers", "دیکد": "revers", "بدافزار": "malware",
    "امنیت وب": "web", "وب": "web", "تحلیل ایستا": "static analysis",
    "شبکه": "network", "جرم یابی": "forensics", "جرم‌یابی": "forensics",
    "هوش مصنوعی": "ai security", "تزریق پرامپت": "prompt injection",
    "آموزش": "learning", "حوادث": "incident", "رمزنگاری": "cryptography",
}

def entries():
    content = (Path(__file__).resolve().parents[1] / "references" / "catalog.md").read_text(encoding='utf-8')
    group = ""
    records = []
    for line in content.splitlines():
        if line.startswith("## "):
            group = line[3:]
        match = re.match(r"^\[([^]]+)\]\(([^)]+)\)\s*\|\s*(.+)$", line)
        if match:
            name, url, description = match.groups()
            records.append({"name": name, "url": url, "description": description.strip(), "group": group})
    return records

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="?", default="")
    parser.add_argument("--list", action="store_true", help="Show all saved resources")
    args = parser.parse_args()
    records = entries()
    query = args.query.strip().casefold()
    if query and not args.list:
        query = ALIASES.get(query, query)
        records = [r for r in records if query in (r["name"] + " " + r["description"]).casefold()]
    print(json.dumps({"count": len(records), "resources": records}, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
