#!/usr/bin/env python3
"""Generate Jace Ho's personal site.

This is a portfolio, not an audit report: who he is, what he has made, every
article in one place, and how to get in touch. Numbers come from the machine
readable inventory in ~/tmp/profile-audit so a rebuild cannot keep a stale claim
alive, but the pages present them as work — not as evidence tables.
"""
from __future__ import annotations

import html
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

AUDIT = Path.home() / "tmp" / "profile-audit"
OUT = Path(__file__).resolve().parent / "dist"
BUILD_DATE = "2026-11-05"
CONTACT_EMAIL = "kimiscircle@gmail.com"

TOPICS = [
    ("Android / 移动工程", ("android", "webview", "hprof", "apk", "gradle", "内存", "线程", "逆向", "flutter")),
    ("算法与机器学习", ("algorithm", "leetcode", "quant", "regress", "machine-learning", "机器学习", "算法", "palindromic", "calculation")),
    ("Linux 与运维", ("linux", "ubuntu", "shell", "ssh", "iptables", "vps", "docker", "grub", "wine")),
    ("随笔与职业", ("life", "career", "age", "diary", "大学", "自我", "职业", "年代", "八公", "随笔")),
    ("科技评论", ("google", "baidu", "windows", "html5", "internet", "浏览器", "苹果", "互联网")),
]


def topic_of(posts) -> str:
    hits = Counter()
    for p in posts:
        s = (p.get("title", "") + " " + p.get("file", "")).lower()
        for label, keys in TOPICS:
            if any(k in s for k in keys):
                hits[label] += 1
                break
        else:
            hits["其他"] += 1
    return " · ".join(f"{k} {v}" for k, v in hits.most_common())


def load(name):
    return json.loads((AUDIT / name).read_text(encoding="utf-8"))


def e(s) -> str:
    return html.escape(str(s if s is not None else ""))


def excerpt(raw, limit: int = 110, title: str = "") -> str:
    """One readable sentence from a post's opening (never raw markdown)."""
    s = str(raw or "")
    s = re.sub(r"```.*?```", " ", s, flags=re.S)
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"^\s{0,3}#{1,6}\s*", "", s, flags=re.M)
    s = re.sub(r"^\s*[-*+>]\s+", "", s, flags=re.M)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"[*`|#_>]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip(" ，,、:：;；-")
    if not s:
        return ""
    if title and s.strip().lower() == str(title).strip().lower():
        return ""
    if re.match(r"(/\*\s*ID:|#include|引用页\s*[:：])", s):
        return ""
    letters = [c for c in s if c.isalpha()]
    if letters and sum(1 for c in letters if c.isascii()) / len(letters) > 0.92:
        if re.search(r"\b(Portland|shoreditch|typewriter|hoodie|lorem ipsum)\b", s, re.I):
            return ""
    return s[:limit].rstrip(" ，,、") + ("…" if len(s) > limit else "")


def owner_repos():
    """Public, non-fork repos on GitHub, newest push first."""
    gh = AUDIT / "gh-all-300.json"
    if gh.exists():
        return [{"name": r["name"], "url": f"https://github.com/JaceHo/{r['name']}",
                 "lang": None, "pushed": (r.get("pushedAt") or "")[:10], "stars": 0,
                 "desc": r.get("description") or ""}
                for r in json.loads(gh.read_text(encoding="utf-8"))
                if not r.get("isPrivate") and not r.get("isFork")]
    return [r for r in load("github-repos-all.json") if not r.get("fork")]


NAV = [("index.html", "首页"), ("writing.html", "文章"),
       ("work.html", "经历与作品"), ("contact.html", "合作")]


def page(title, body, active, note=""):
    body = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", body, flags=re.S)
    nav = "".join(f'<a href="{h}"{" class=on" if h == active else ""}>{t}</a>' for h, t in NAV)
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#fbfaf7" media="(prefers-color-scheme:light)">
<meta name="theme-color" content="#0f1113" media="(prefers-color-scheme:dark)">
<meta name="description" content="Jace Ho：写作者，Android 与跨平台工程师。文章、作品与合作方式。">
<title>{e(title)}</title>
<link rel="stylesheet" href="style.css"></head>
<body>
<header><div class="wrap"><a class="brand" href="index.html">Jace Ho</a>
<nav>{nav}</nav></div></header>
<main class="wrap">
{body}
</main>
<footer><div class="wrap"><span>{e(note)}</span><span><a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a></span></div></footer>
</body></html>
"""


CSS = """
:root{
  --bg:#fbfaf7;--panel:#ffffff;--ink:#16181d;--mut:#6b7280;--faint:#98a0aa;
  --line:#e7e4de;--accent:#1f5f5b;--accent-soft:#eef4f2;--radius:12px;--maxw:780px;
  color-scheme:light dark;
}
@media (prefers-color-scheme:dark){
  :root{--bg:#0f1113;--panel:#15181b;--ink:#e9e7e3;--mut:#9ba3ad;--faint:#6e7681;
        --line:#252a2f;--accent:#7fc0b6;--accent-soft:#16211f}
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);
  font:16px/1.8 ui-sans-serif,-apple-system,"PingFang SC","Hiragino Sans GB","Noto Sans SC","Microsoft YaHei",sans-serif;
  -webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
.wrap{max-width:var(--maxw);margin:0 auto;padding:0 24px}
header{position:sticky;top:0;z-index:20;border-bottom:1px solid var(--line);
  background:var(--bg);background:color-mix(in srgb,var(--bg) 88%,transparent);
  -webkit-backdrop-filter:saturate(1.3) blur(10px);backdrop-filter:saturate(1.3) blur(10px)}
header .wrap{display:flex;align-items:center;justify-content:space-between;gap:18px;min-height:58px}
.brand{font-size:15px;font-weight:650;letter-spacing:-.01em;color:var(--ink);text-decoration:none}
nav{display:flex;gap:2px;flex-wrap:wrap}
nav a{color:var(--mut);text-decoration:none;font-size:13.5px;padding:6px 10px;border-radius:8px;
  transition:color .15s ease,background .15s ease}
nav a:hover{color:var(--ink);background:var(--accent-soft)}
nav a.on{color:var(--ink);background:var(--accent-soft);font-weight:550}
main{padding:58px 24px 8px}
h1{font-size:clamp(27px,4vw,38px);line-height:1.16;letter-spacing:-.022em;font-weight:680;margin:0 0 16px}
h2{display:flex;align-items:center;gap:14px;font-size:15px;font-weight:650;letter-spacing:.01em;
  margin:50px 0 14px;color:var(--ink)}
h2::after{content:"";flex:1;height:1px;background:var(--line)}
h3{font-size:14.5px;font-weight:600;margin:30px 0 8px;color:var(--ink)}
p{margin:0 0 14px}
.eyebrow{font-size:12px;letter-spacing:.16em;text-transform:uppercase;color:var(--accent);
  font-weight:600;margin:0 0 12px}
.lede{font-size:clamp(17px,1.7vw,19px);line-height:1.7;color:var(--ink);margin:0 0 8px;max-width:62ch}
.sub{color:var(--mut);font-size:15px;line-height:1.75;margin:0 0 26px;max-width:62ch}
.stats{display:flex;flex-wrap:wrap;gap:14px 30px;padding:16px 0;margin:6px 0 4px;
  border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.stat{display:flex;flex-direction:column;gap:1px}
.stat b{font-size:19px;font-weight:650;letter-spacing:-.01em;font-variant-numeric:tabular-nums}
.stat span{font-size:12px;color:var(--mut)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:14px;margin:16px 0 4px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);
  padding:18px 18px 15px;font-size:14.5px;line-height:1.72;
  transition:border-color .18s ease,transform .18s ease}
.card:hover{border-color:color-mix(in srgb,var(--accent) 42%,var(--line));transform:translateY(-1px)}
.card b{display:block;font-size:15px;font-weight:650;margin-bottom:6px}
.card small{display:block;margin-top:9px;color:var(--mut);font-size:13px;line-height:1.62}
.card a{text-decoration:none;color:inherit}
.workgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin:14px 0 4px}
.work{display:block;padding:16px 18px;border:1px solid var(--line);border-radius:var(--radius);
  background:var(--panel);text-decoration:none;transition:border-color .18s ease,transform .18s ease}
.work:hover{border-color:color-mix(in srgb,var(--accent) 42%,var(--line));transform:translateY(-1px);
  text-decoration:none}
.work b{display:block;font-size:14.5px;font-weight:640;color:var(--ink);margin-bottom:5px}
.work span{display:block;font-size:13px;line-height:1.62;color:var(--mut)}
.work em{display:block;margin-top:8px;font-style:normal;font-size:12px;color:var(--faint)}
.year{font-size:13px;letter-spacing:.14em;color:var(--accent);font-weight:650;margin:38px 0 4px}
.postlist{list-style:none;padding:0;margin:0}
.postlist li{padding:15px 0;border-bottom:1px solid var(--line)}
.postlist a{font-size:16px;font-weight:550;color:var(--ink);text-decoration:none}
.postlist a:hover{color:var(--accent)}
.postlist time{display:block;font-size:12.5px;color:var(--faint);font-variant-numeric:tabular-nums;
  margin-top:3px;letter-spacing:.02em}
.postlist p{color:var(--mut);font-size:14px;line-height:1.7;margin:5px 0 0;max-width:64ch}
.plainlist{list-style:none;padding:0;margin:0}
.plainlist li{padding:9px 0;border-bottom:1px solid var(--line);font-size:15px;line-height:1.6}
.plainlist a{color:var(--ink);text-decoration:none}
.plainlist a:hover{color:var(--accent)}
.plainlist time{color:var(--faint);font-size:12.5px;margin-right:10px;font-variant-numeric:tabular-nums}
.cta{display:inline-block;padding:11px 20px;border-radius:10px;background:var(--accent);
  color:#fff !important;font-size:14.5px;font-weight:550;text-decoration:none}
@media (prefers-color-scheme:dark){.cta{color:#08110f !important}}
.cta:hover{opacity:.92;text-decoration:none}
.links{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0 0}
.links a{border:1px solid var(--line);padding:9px 15px;border-radius:9px;font-size:14px;
  color:var(--ink);text-decoration:none}
.links a:hover{border-color:var(--accent);color:var(--accent);text-decoration:none}
table{border-collapse:collapse;width:100%;font-size:14px;margin:14px 0 8px;
  border-top:1px solid var(--line)}
th,td{padding:10px 12px;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}
th{font-size:12px;letter-spacing:.03em;color:var(--mut);font-weight:600;
  background:var(--accent-soft);white-space:nowrap}
tr:nth-child(even) td{background:color-mix(in srgb,var(--ink) 2%,transparent)}
td.n{font-variant-numeric:tabular-nums;white-space:nowrap;color:var(--ink)}
a{color:var(--accent);text-decoration:none;text-underline-offset:3px}
a:hover{text-decoration:underline}
ul{padding-left:20px;margin:0 0 14px}
li{margin:5px 0}
.note{background:var(--accent-soft);border:1px solid var(--line);border-left:3px solid var(--accent);
  border-radius:8px;padding:14px 18px;margin:22px 0;font-size:14px;line-height:1.72}
small{color:var(--mut)}
code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.88em;
  background:var(--accent-soft);padding:.1em .36em;border-radius:5px}
footer{border-top:1px solid var(--line);margin-top:66px;padding:20px 0 44px;
  color:var(--faint);font-size:13px}
footer .wrap{display:flex;justify-content:space-between;gap:14px;flex-wrap:wrap}
footer a{color:var(--faint)}
@media(max-width:680px){
  .wrap{padding:0 18px}main{padding:38px 18px 8px}
  nav a{padding:5px 8px;font-size:13px}
  table{display:block;overflow-x:auto;white-space:nowrap;font-size:13px}
  th,td{padding:8px 10px}
  h2{margin-top:38px}
}
"""


def index_html(c):
    body = f"""
<p class="eyebrow">北京 · 2011 — 2026</p>
<h1>Jace Ho</h1>
<p class="lede">写代码，也写东西。11 年 Android 与跨平台工程，现在做量化交易与 agent 运行底座。</p>
<p class="sub">这一页是我的作品与履历。如果你在做产品、需要靠谱的工程落地，或者想聊量化与 agent —— 欢迎联系。</p>
<div class="stats">
<div class="stat"><b>{c["total_articles"]}</b><span>篇文章</span></div>
<div class="stat"><b>{c["app_n"]}</b><span>个上架 App</span></div>
<div class="stat"><b>{c["own_n"]}</b><span>个开源项目</span></div>
<div class="stat"><b>2011 — 2026</b><span>写到现在</span></div>
</div>

<h2>我在做什么</h2>
<div class="grid">
<div class="card"><b>量化交易</b>因子、组合、生产回测。先胜后战：一条闭环跑出正收益才扩容，
不按期望值下注。<br><small>Jetson 出特征 → 本机全量走查 → 份额账本决定去留。</small></div>
<div class="card"><b>Agent 运行底座</b>模型网关、工具中枢、任务调度、跨会话记忆、编排层、运维控制台，
全部自己写，每天在跑。<br><small>可公开的部分见 <code>AgentMem</code> 与 <code>CtrlNect</code>。</small></div>
<div class="card"><b>出海产品</b>Android / Flutter 从 0 到上架，2026 年在做女性向与图像、短视频赛道。<br>
<small>蒲公英 {c["app_n"]} 个包，最早的 2019-09。</small></div>
</div>

<h2>代表作品</h2>
<div class="workgrid">
{c["work_cards"]}
</div>
<p><small>完整清单见 <a href="work.html">经历与作品</a>。</small></p>

<h2>合作</h2>
<p>我能帮上的：Android / Flutter 应用从 0 到上架；量化研究与回测工程；
agent 工具链与运行底座；把一个想法做成能跑起来的产品。也接设计与前端实现。</p>
<p>如果你有想做的产品，或者想一起做点东西，直接找我：</p>
<a class="cta" href="mailto:{CONTACT_EMAIL}">发邮件聊聊</a>
<div class="links">
<a href="https://github.com/JaceHo">GitHub</a>
<a href="writing.html">看看我写过什么</a>
<a href="contact.html">其他联系方式</a>
</div>
"""
    return page("Jace Ho · 写代码，也写东西", body, "index.html")


def writing_html(c):
    years = ""
    for year in sorted(c["by_year"], reverse=True):
        items = "".join(
            f'<li><a href="{c["post_base"]}{e(p["slug"])}/">{e(p["title"])}</a>'
            f'<time>{e(p["date"])}</time>'
            f'<p>{e(excerpt(p.get("gist", ""), title=p.get("title", "")) or "—")}</p></li>'
            for p in c["by_year"][year]
        )
        years += f'<div class="year">{year}</div><ul class="postlist">{items}</ul>'

    # Articles whose full body survived the scrape are archived inside the site
    # (/_mp/ -> /mp/<wxid>/). The rest only have a title and an outbound link.
    mp_local = {b["url"] for b in load("mp-bodies.json")
                if b.get("url") and len(b.get("text") or "") >= 200}

    def mp_row(m):
        title = e(m["title"])
        head = f'<a href="{e(m["url"])}">{title}</a>' if m.get("url") else title
        mirror = ""
        if m.get("url") in mp_local:
            wid = m["url"].rstrip("/").rsplit("/", 1)[-1]
            mirror = f' · <a href="{c["post_base"]}mp/{e(wid)}/">站内副本</a>'
        return f'<li>{head}{mirror}<time>{e(m["date"])}</time></li>'

    mp = "".join(mp_row(m) for m in sorted(c["mp"], key=lambda m: m.get("date") or "", reverse=True))

    # The 5 CSDN-only pieces now have on-site copies at /csdn/<id>/. The other 5
    # CSDN posts are 2016 blog cross-posts and have no /csdn/ page, so only link
    # what actually exists.
    csdn_dir = Path(__file__).resolve().parent / ".master-src" / "JaceHo-jaceho.github.io-25f451c" / "_csdn"
    csdn_mirrored = {p.stem for p in csdn_dir.glob("*.md")} if csdn_dir.is_dir() else set()

    def csdn_row(t, u):
        title = e(t)
        head = f'<a href="{e(u)}">{title}</a>'
        m = re.search(r"/details/(\d+)", u)
        mirror = ""
        if m and m.group(1) in csdn_mirrored:
            mirror = f' · <a href="{c["post_base"]}csdn/{e(m.group(1))}/">站内副本</a>'
        return f'<li>{head}{mirror}</li>'

    csdn = "".join(csdn_row(t, u) for t, u in c["csdn"])
    js = "".join(f'<li><a href="{e(u)}">{e(t)}</a></li>' for t, u in c["jianshu"])

    body = f"""
<h1>文章</h1>
<p class="sub">2011 年写到现在。这里按时间归档全部文章：自建博客 {c["blog_n"]} 篇，
公众号 {c["mp_n"]} 条发布，CSDN {c["csdn_n"]} 篇，简书 {c["js_n"]} 篇。</p>

<h2>自建博客 · 2011 — 2016</h2>
<p class="sub">那五年的原文都还在 GitHub 上，点标题看源码。绝大多数是中文随笔与英文技术笔记混着写。</p>
{years}

<h2>公众号 · 2023 — 2026</h2>
<p class="sub">{len(mp_local)} 篇已在站内存档（<a href="{c["post_base"]}mp/">/mp/</a>，纯文本副本），其余只留标题和外链。</p>
<ul class="plainlist">{mp}</ul>

<h2>CSDN · 2016 — 2023</h2>
<p class="sub">10 篇里 5 篇是 2016 博客旧文的跨站同步；另外 5 篇只发在 CSDN，正文和配图都搬进了 <a href="{c["post_base"]}csdn/">/csdn/</a>。</p>
<ul class="plainlist">{csdn}</ul>

<h2>简书 · 2019</h2>
<ul class="plainlist">{js}</ul>

<p class="sub">想看最近在写什么，去 <a href="https://github.com/JaceHo">GitHub</a> 或公众号「智谈局」。</p>
"""
    return page("文章 · Jace Ho", body, "writing.html")


def work_html(c):
    body = f"""
<h1>经历与作品</h1>
<p class="sub">先造东西，再写怎么用。下面是这些年做过的产品、开源项目与自研底座。</p>

<h2>时间线</h2>
<table>
<tr><th>时间</th><th>做了什么</th></tr>
{c["timeline_rows"]}
</table>

<h2>上架产品 · {c["app_n"]} 个</h2>
<p class="sub">从企业服务到网文出海，再到 AI 图像与女性向。全部走过 Google Play / App Store 的上架流程。</p>
<table>
<tr><th>#</th><th>产品</th><th>平台</th><th>上线</th></tr>
{c["app_rows"]}
</table>

<h2>开源项目 · {c["own_n"]} 个</h2>
<div class="workgrid">
{c["repo_cards"]}
</div>

<h2>自研底座</h2>
<p>一台本机跑着自研的 agent 运行底座：模型网关、工具中枢、定时与长任务执行、跨会话记忆、编排层、运维控制台，
外加一个每 30 秒自检的 watchdog —— 它除了探端口，还探<strong>构建新鲜度</strong>：
代码改了、进程还在跑旧构建，是最贵的一类「看起来正常」。</p>
<p>这套东西没有开源全部，可公开的两块是
<a href="https://github.com/JaceHo/AgentMem">AgentMem</a>（本地持久记忆，MCP / LangChain / LangGraph / CrewAI / AutoGen）
与 <a href="https://github.com/JaceHo/CtrlNect">CtrlNect</a>（自托管的多会话 agent 控制台）。</p>
<p><small>另有若干私有仓库（量化研究镜像、产品源码、内部工具），名称不在这里公开。</small></p>
"""
    return page("经历与作品 · Jace Ho", body, "work.html")


def contact_html(c):
    body = f"""
<h1>合作</h1>
<p class="sub">我在北京。做产品、写代码、也写字。如果你有想做的事，欢迎直接联系。</p>

<h2>可以一起做什么</h2>
<div class="grid">
<div class="card"><b>产品从 0 到上架</b>Android / Flutter 全流程：架构、实现、性能、上架与迭代。
做过 {c["app_n"]} 个上架包，踩过的坑够多。<br><small>适合：要快速把想法做成能用的 App。</small></div>
<div class="card"><b>量化与回测工程</b>因子研究、组合构建、生产级回测与风控。<br>
<small>适合：有策略想法，缺一套能跑、能验证的工程。</small></div>
<div class="card"><b>Agent 与工具链</b>模型网关、工具调用、记忆、编排与运维。
自己每天在用的那一套。<br><small>适合：想把 AI 能力接进真实业务流程。</small></div>
</div>

<h2>联系我</h2>
<p>邮件最快：</p>
<a class="cta" href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>
<div class="links">
<a href="https://github.com/JaceHo">GitHub · JaceHo</a>
<a href="https://www.linkedin.com/in/jayceeho/">LinkedIn</a>
<a href="https://twitter.com/jace_ho">Twitter · @jace_ho</a>
</div>
<p class="sub" style="margin-top:18px">公众号「智谈局」是我的写作主场。作品见
<a href="work.html">经历与作品</a>，文章见 <a href="writing.html">文章</a>。</p>

<h2>关于转载与引用</h2>
<p>文章欢迎转载，注明出处即可。代码以各仓库的 LICENSE 为准。</p>
"""
    return page("合作 · Jace Ho", body, "contact.html")


# The 2016 theme shipped a lorem-ipsum post. It is not my writing, so the file
# stays in the repo but is unpublished on the blog; keep it out of every count
# here too, or /me/ would claim one article more than /posts/ shows.
DEMO_POSTS = {"2012-05-22-readability-post.md"}


def main():
    posts = [p for p in load("jekyll-full.json") if p.get("file") not in DEMO_POSTS]
    for p in posts:
        p["slug"] = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", p["file"]).rsplit(".", 1)[0]
    mp = load("mp-publish.json")
    inv = load("inventory.json")
    gitee = load("gitee-repos.json")
    apps = inv["pgyer_apps"]
    repos = owner_repos()

    by_year = defaultdict(list)
    for p in posts:
        by_year[p["date"][:4]].append(p)
    for v in by_year.values():
        v.sort(key=lambda x: x["date"], reverse=True)

    known = {"jaceho.github.io": "2011—2016 那 62 篇文章的源码（本站的来路）"}
    picks = ["AgentMem", "CtrlNect", "ios2and", "DeepResearchAgent", "techgen", "three_men"]
    by_name = {r["name"]: r for r in repos}
    cards = []
    for name in picks:
        r = by_name.get(name)
        if not r:
            continue
        desc = (r.get("desc") or known.get(name) or "").strip()
        cards.append(
            f'<a class="work" href="{e(r["url"])}"><b>{e(name)}</b>'
            f'<span>{e(desc[:118])}</span><em>{e(r.get("pushed") or "")}</em></a>')
    if len(cards) < 6:
        for r in sorted(repos, key=lambda r: r.get("pushed") or "", reverse=True):
            if len(cards) >= 6:
                break
            if r["name"] in picks:
                continue
            cards.append(
                f'<a class="work" href="{e(r["url"])}"><b>{e(r["name"])}</b>'
                f'<span>{e((r.get("desc") or known.get(r["name"]) or "—")[:118])}</span>'
                f'<em>{e(r.get("pushed") or "")}</em></a>')

    repo_cards = "".join(
        f'<a class="work" href="{e(r["url"])}"><b>{e(r["name"])}</b>'
        f'<span>{e((r.get("desc") or known.get(r["name"]) or "—")[:118])}</span>'
        f'<em>{e(r.get("pushed") or "")}</em></a>'
        for r in sorted(repos, key=lambda r: r.get("pushed") or "", reverse=True))

    app_rows = "".join(
        f'<tr><td class="n">{i + 1}</td><td>{e(n)}</td><td>{e(pf)}</td><td class="n">{e(d)}</td></tr>'
        for i, (n, pf, d) in enumerate(sorted(apps, key=lambda a: a[2])))

    timeline_rows = "".join(
        f'<tr><td class="n">{e(y)}</td><td>{f}</td></tr>'
        for y, f in [
            ("2011 — 2013", "技术 + 随笔双语写作高峰，五年里 57 篇落在这三年"),
            ("2016", "转向 Android 深度工程：WebView / hprof / 图片 / 线程进程 / ML 回归"),
            ("2019-09", "第一个上架产品《服务无忧 iOS》；同月起在 CSDN、简书密集发文"),
            ("2020", "企业交付期：服务无忧 Android、smartbpo"),
            ("2022", "网文与短剧出海：先锋服务、InsNovel、WeStory"),
            ("2023-10", "公众号「智谈局」开号"),
            ("2025", "量化与工具化：fincron、techgen、three_men（AlphaZero）、PhysiQ"),
            ("2026", "Agent 基建密集期：AgentMem、CtrlNect、ios2and、DeepResearchAgent；产品端 7 个新包"),
        ])

    counts = dict(
        total_articles=len(posts) + len(inv["csdn_articles"]) + len(inv["jianshu_articles"]) + len(mp),
        blog_n=len(posts), mp_n=len(mp),
        csdn_n=len(inv["csdn_articles"]), js_n=len(inv["jianshu_articles"]),
        app_n=len(apps), own_n=len(repos),
        by_year=dict(by_year), mp=mp,
        csdn=inv["csdn_articles"], jianshu=inv["jianshu_articles"],
        work_cards="".join(cards), repo_cards=repo_cards,
        app_rows=app_rows, timeline_rows=timeline_rows,
        blob="https://github.com/JaceHo/jaceho.github.io/blob/master/",
        post_base="https://jaceho.github.io/",
    )

    try:
        OUT.mkdir(exist_ok=True)
    except FileExistsError:
        pass
    # Idempotent rebuild. dist/ is generated output, so a page that is no longer
    # produced (e.g. the retired evidence.html) must not survive a rebuild —
    # publish_via_api.py uploads whatever is in dist/, ghosts included.
    for stale in list(OUT.glob("*.html")) + list(OUT.glob("*.css")):
        stale.unlink()
    (OUT / "style.css").write_text(CSS, encoding="utf-8")
    for name, fn in [("index.html", index_html), ("writing.html", writing_html),
                     ("work.html", work_html), ("contact.html", contact_html)]:
        (OUT / name).write_text(fn(counts), encoding="utf-8")

    # Structure gates: a page that renders badly still has bytes, so assert shape.
    for f in OUT.glob("*.html"):
        s = f.read_text(encoding="utf-8")
        if s.count("<h1>") != 1:
            raise SystemExit(f"build check FAILED: {f.name} h1 count = {s.count('<h1>')}")
        if re.search(r"<td[^>]*>\s*</td>", s):
            raise SystemExit(f"build check FAILED: {f.name} has empty cells")
        if "####" in s:
            raise SystemExit(f"build check FAILED: {f.name} leaks raw markdown")

    print(f"built -> {OUT} (blog {len(posts)}, mp {len(mp)}, repos {len(repos)}, apps {len(apps)})")


if __name__ == "__main__":
    main()
