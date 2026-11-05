#!/usr/bin/env python3
"""Recover the 5 CSDN pieces that exist nowhere else, into `_csdn/`.

These 5 were never on the blog (the other 5 CSDN posts are cross-posts of 2016
blog posts). The profile-audit scrape only recorded metrics for CSDN — no bodies
— so the text only lived on blog.csdn.net.

curl cannot be trusted here: a bare UA gets 521 from the edge, and with a browser
UA the same URL sometimes returns the article and sometimes a shell with no
#content_views at all. So the capture is done in a real browser (ego-browser),
which sees exactly what a reader sees; the HTML it saves is the input here.

    ego-browser -> /tmp/csdn/<id>.html        (capture, done once)
    python3 gen_csdn.py --dry                 (report)
    python3 gen_csdn.py                       (write _csdn/*.md)
"""
import html
import json
import os
import re
import sys

SRC = "/tmp/csdn"
BLOG = os.path.expanduser("~/code/jaceho-site/.master-src/JaceHo-jaceho.github.io-25f451c")
OUT = os.path.join(BLOG, "_csdn")
IMG_MAP = os.path.join(SRC, "img-map.json")

# CSDN furniture inside #content_views
DROP = re.compile(r"<(script|style|svg|button|noscript|iframe)\b.*?</\1>", re.S | re.I)
EMPTY_ANCHOR = re.compile(r'<a\s+(?:name|id)="[^"]*"\s*>\s*</a>', re.I)
TABLE = re.compile(r"<table\b.*?</table>", re.S | re.I)
IMG = re.compile(r'<img\b[^>]*?src="([^"]+)"[^>]*>', re.I)
BLOCK = re.compile(
    r"(<h[1-6][^>]*>|</h[1-6]>|<p[^>]*>|</p>|<pre[^>]*>|</pre>|<li[^>]*>|</li>"
    r"|<br\s*/?>|<blockquote[^>]*>|</blockquote>|<div[^>]*>|</div>)", re.I)

# Only these flush the current buffer. Anything else that starts with "<"
# (code, a, span, strong, table cells…) stays inside it, because the text inside
# those tags is the article — dropping the token drops the sentence with it.
FLUSH_OPEN = ("<p", "</p", "<div", "</div", "<blockquote", "</blockquote")

# csdn's "run code" arrow, 203 bytes of UI
JUNK_IMG = ("icon-arrowwhite",)

# CSDN puts a language badge and a 运行 button inside the code block; text-only
# extraction turns them into one-token "code blocks" that say nothing.
# article:published_time, read off each page during the browser capture. The
# date shown in CSDN's own header is a "last edited" date and disagrees.
DATES = {
    "142605550": "2016-08-16",
    "102699112": "2019-10-23",
    "102771045": "2019-10-27",
    "129336860": "2023-03-04",
    "132683643": "2023-09-05",
}

CODE_LABELS = {
    "python", "java", "javascript", "js", "c", "cpp", "c++", "c#", "go", "rust",
    "php", "sql", "shell", "bash", "html", "css", "json", "xml", "yaml", "kotlin",
    "swift", "objective-c", "ruby", "perl", "lua", "dart", "typescript", "ts",
    "运行", "复制代码", "ai代码解释", "code",
}


def load_pub():
    A = os.path.expanduser("~/tmp/profile-audit")
    csdn = json.load(open(f"{A}/csdn-bodies.json", encoding="utf-8"))
    return {c["url"].rstrip("/").rsplit("/", 1)[-1]: c for c in csdn}


def clean_table(t: str) -> str:
    t = re.sub(r"<(script|style)\b.*?</\1>", "", t, flags=re.S | re.I)
    t = re.sub(r"<t[dh]\b[^>]*>", lambda m: "<td>", t)
    t = re.sub(r"<table\b[^>]*>", "<table>", t)
    t = re.sub(r"</?(thead|tbody|tfoot)\b[^>]*>", "", t)
    t = re.sub(r"<tr\b[^>]*>", "<tr>", t)
    t = re.sub(r"<br\s*/?>", " ", t)
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    cells = re.split(r"(<tr>|</tr>|<td>|</td>)", t)
    out = []
    for c in cells:
        if c.lower() in ("<tr>", "</tr>", "<td>", "</td>") or not c.strip():
            out.append(c)
            continue
        text = re.sub(r"[ \t\u00a0]+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip()
        out.append(html.escape(text, quote=False))
    return "".join(out).strip()


def to_blocks(inner: str, aid: str, imgs: dict) -> list:
    inner = DROP.sub(" ", inner)
    inner = EMPTY_ANCHOR.sub("", inner)
    inner = re.sub(r"<!--.*?-->", " ", inner, flags=re.S)

    tables = []

    def hold_table(m):
        tables.append(clean_table(m.group(0)))
        return "\x00TBL%d\x00" % (len(tables) - 1)

    inner = TABLE.sub(hold_table, inner)

    def hold_img(m):
        src = m.group(1)
        if any(j in src for j in JUNK_IMG) or src not in imgs:
            return ""
        return "\x00IMG%s\x00" % imgs[src]

    inner = IMG.sub(hold_img, inner)

    out, buf, mode, level = [], [], "p", 2

    def emit_blocks(text_buf):
        """Turn a mixed text/image buffer into <p>/<figure>/<pre> blocks."""
        raw = html.unescape(re.sub(r"<[^>]+>", " ", "".join(text_buf)))
        for part in re.split(r"(\x00(?:IMG|TBL)[^\x00]*\x00)", raw):
            if not part:
                continue
            if part.startswith("\x00IMG"):
                name = part[4:-1]
                out.append('<figure><img src="/assets/csdn/%s/%s" alt="" loading="lazy"></figure>' % (aid, name))
            elif part.startswith("\x00TBL"):
                out.append('<div class="tbl">%s</div>' % tables[int(part[4:-1])])
            else:
                text = re.sub(r"[ \t\u00a0]+", " ", part).strip()
                if len(text) < 2:
                    continue
                if mode == "pre":
                    if text.strip().lower() in CODE_LABELS:
                        continue
                    out.append("<pre><code>%s</code></pre>" % html.escape(text, quote=False))
                elif mode == "h" and len(text) <= 40:
                    # CSDN authors style whole sentences as h5; a heading that long
                    # is a paragraph wearing a heading's clothes. Demote the level
                    # too: these pages already have an h1 title.
                    lv = min(max(level, 2), 4)
                    out.append("<h%d>%s</h%d>" % (lv, html.escape(text, quote=False), lv))
                elif mode == "li":
                    out.append("<li>%s</li>" % html.escape(text, quote=False))
                else:
                    out.append("<p>%s</p>" % html.escape(text, quote=False))

    for tok in BLOCK.split(inner):
        if not tok:
            continue
        low = tok.lower()
        if low.startswith("<h") and len(tok) > 2 and tok[2].isdigit():
            emit_blocks(buf); buf = []; mode, level = "h", int(tok[2])
        elif low.startswith("</h"):
            emit_blocks(buf); buf = []; mode = "p"
        elif low.startswith("<pre"):
            emit_blocks(buf); buf = []; mode = "pre"
        elif low.startswith("</pre"):
            emit_blocks(buf); buf = []; mode = "p"
        elif low.startswith("<li"):
            emit_blocks(buf); buf = []; mode = "li"
        elif low.startswith("</li"):
            emit_blocks(buf); buf = []; mode = "p"
        elif low.startswith("<br"):
            buf.append(" ")
        elif low.startswith(FLUSH_OPEN):
            emit_blocks(buf); buf = []
        else:
            buf.append(tok)
    emit_blocks(buf)
    # wrap runs of <li> in a <ul>: bare <li> outside a list is invalid and loses
    # the indent, which is where half of this article's structure lives.
    wrapped, run = [], []
    for b in out:
        if b.startswith("<li>"):
            run.append(b)
            continue
        if run:
            wrapped.append("<ul>%s</ul>" % "".join(run))
            run = []
        wrapped.append(b)
    if run:
        wrapped.append("<ul>%s</ul>" % "".join(run))
    return wrapped


def main():
    dry = "--dry" in sys.argv
    imgs = json.load(open(IMG_MAP, encoding="utf-8"))
    pub = load_pub()
    files = sorted(f for f in os.listdir(SRC) if f.endswith(".html"))

    made = []
    for f in files:
        aid = f[:-5]
        raw = open(os.path.join(SRC, f), encoding="utf-8", errors="replace").read()
        blocks = to_blocks(raw, aid, imgs.get(aid, {}))
        chars = sum(len(re.sub(r"<[^>]+>", "", b)) for b in blocks)
        rec = pub.get(aid, {})
        made.append({"id": aid, "title": rec.get("title", aid).strip(), "url": rec.get("url", ""),
                     "blocks": blocks, "chars": chars})
        print(f"  {len(blocks):>3} blocks  {chars:>6} chars  {rec.get('title','')[:34]}")

    if dry:
        big = max(made, key=lambda m: m["chars"])
        print(f"\n--- {big['title']} ---")
        for b in big["blocks"][:8]:
            print("   ", re.sub(r"\s+", " ", b)[:130])
        return

    os.makedirs(OUT, exist_ok=True)
    for stale in os.listdir(OUT):
        if stale.endswith(".md"):
            os.unlink(os.path.join(OUT, stale))

    for m in made:
        fm = [
            "---",
            "layout: archive",
            'title: "%s"' % m["title"].replace('"', '\\"'),
            "permalink: /csdn/%s/" % m["id"],
            "date: %s" % DATES.get(m["id"], "2019-01-01"),
            "source: %s" % m["url"],
            'platform: "CSDN"',
            'back: "/csdn/"',
            'back_label: "← CSDN 全部 5 篇"',
            "blocks: %d" % len(m["blocks"]),
            "---",
        ]
        with open(os.path.join(OUT, m["id"] + ".md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(fm) + "\n\n" + "\n\n".join(m["blocks"]) + "\n")
    print(f"wrote {len(made)} files -> {OUT}")

    # prune the images nothing references (the 203-byte run-code arrows)
    for m in made:
        folder = os.path.join(BLOG, "assets", "csdn", m["id"])
        if not os.path.isdir(folder):
            continue
        used = set(re.findall(r"/assets/csdn/%s/([^\"]+)" % m["id"], "\n".join(m["blocks"])))
        removed = 0
        for name in sorted(os.listdir(folder)):
            if name not in used:
                os.unlink(os.path.join(folder, name))
                removed += 1
        if removed:
            print(f"  pruned {removed} unused image(s) in assets/csdn/{m['id']}")


if __name__ == "__main__":
    main()
