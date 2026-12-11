#!/usr/bin/env python3
"""Tells whether Android Auto was updated on Google Play after our table was last checked.

Prints `old=true|false` and `updated=YYYY-MM-DD` for GitHub Actions. Fails when the date cannot be
read, so that a change of the Play page is noticed instead of looking like "nothing new".
"""
import datetime
import json
import re
import sys
import urllib.request

URL = "https://play.google.com/store/apps/details?id=com.google.android.projection.gearhead&hl=en&gl=US"


def updated_on(page):
    m = re.search(r">Updated on</div><div[^>]*>([A-Z][a-z]{2} \d{1,2}, \d{4})<", page)
    return datetime.datetime.strptime(m.group(1), "%b %d, %Y").date() if m else None


def main():
    request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as r:
        date = updated_on(r.read().decode("utf-8", "replace"))
    if not date:
        sys.exit("Could not find the update date on the Play page")
    with open("aa_protocol.json") as f:
        table = json.load(f)
    old = date > datetime.date.fromisoformat(table["checkedOn"])
    print(f"old={str(old).lower()}\nupdated={date}\nchecked={table['checkedOn']}\naa={table['androidAutoVersion']}")


if __name__ == "__main__":
    main()
