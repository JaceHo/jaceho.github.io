#!/usr/bin/env python3
"""Generate the 公众号 archive (`_mp/`) from the scraped bodies.

Source of truth: ~/tmp/profile-audit/
  mp-publish.json  46 publish records (date / title / url / reads / status)
  mp-bodies.json   38 of them with a scraped body

The scrape is plain innerText: one long line, paragraph breaks flattened to a
single space. Splitting after a CJK sentence end followed by a space restores
readable paragraphs (median ~145 chars on the longest piece) without inventing
structure the original did not have.

7 records are dropped: their scraped body is a preview stub (0-143 chars), not
the article. They stay listed on /me/writing.html with a link to the original.

    python3 gen_mp.py            # write _mp/*.md, mp/index.html, _layouts/mp.html
    python3 gen_mp.py --dry      # report only
"""
import html
import json
import os
import re
import sys

AUDIT = os.path.expanduser("~/tmp/profile-audit")
BLOG = os.path.expanduser("~/code/jaceho-site/.master-src/JaceHo-jaceho.github.io-25f451c")
OUT = os.path.join(BLOG, "_mp")
MIN_CHARS = 200           # below this the "body" is a teaser, not the article

BODY_SPLIT = re.compile(r"(?<=[。！？；]) +")
SAFE = re.compile(r"[^A-Za-z0-9_-]")


def paragraphs(text: str) -> list:
    parts = [p.strip() for p in BODY_SPLIT.split(text) if p.strip()]
    # A paragraph that is just a heading glued to its sentence stays one paragraph;
    # nothing to do here beyond dropping empties.
    return parts


def wxid(url: str) -> str:
    tail = url.rstrip("/").rsplit("/", 1)[-1]
    return SAFE.sub("", tail)


def main():
    dry = "--dry" in sys.argv
    bodies = json.load(open(f"{AUDIT}/mp-bodies.json", encoding="utf-8"))
    pub = {p["url"]: p for p in json.load(open(f"{AUDIT}/mp-publish.json", encoding="utf-8")) if p.get("url")}

    rows = []
    for b in bodies:
        text = (b.get("text") or "").strip()
        p = pub.get(b.get("url"))
        if not p or len(text) < MIN_CHARS:
            continue
        rows.append({"date": p["date"], "title": p["title"].strip(), "url": b["url"],
                     "reads": p.get("reads"), "words": p.get("words"), "text": text})
    rows.sort(key=lambda r: (r["date"], r["url"]))

    seen = {}
    for r in rows:
        base = wxid(r["url"])
        n = seen.get(base, 0) + 1
        seen[base] = n
        r["slug"] = base if n == 1 else f"{base}-{n}"

    total = sum(len(r["text"]) for r in rows)
    print(f"pages: {len(rows)}   chars: {total}   avg: {total // max(len(rows), 1)}")
    if dry:
        for r in rows[:5]:
            print(" ", r["date"], r["slug"], r["title"][:30])
        return

    os.makedirs(OUT, exist_ok=True)
    for stale in os.listdir(OUT):
        if stale.endswith(".md"):
            os.unlink(os.path.join(OUT, stale))

    for r in rows:
        paras = paragraphs(r["text"])
        body = "\n\n".join("<p>%s</p>" % html.escape(p, quote=False) for p in paras)
        fm = [
            "---",
            "layout: archive",
            'platform: "公众号「智谈局」"',
            'back: "/mp/"',
            'back_label: "← 公众号全部 32 篇"',
            'title: "%s"' % r["title"].replace('"', '\\"'),
            "date: %s" % r["date"],
            "permalink: /mp/%s/" % r["slug"],
            "source: %s" % r["url"],
            "reads: %s" % (r["reads"] if r.get("reads") is not None else "null"),
            "words: %s" % (r["words"] if r.get("words") is not None else "null"),
            "paragraphs: %d" % len(paras),
            "---",
        ]
        with open(os.path.join(OUT, r["slug"] + ".md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(fm) + "\n\n" + body + "\n")

    print(f"wrote {len(rows)} files -> {OUT}")


if __name__ == "__main__":
    main()
