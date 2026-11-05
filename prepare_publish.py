#!/usr/bin/env python3
"""Prepare (never push) a Pages-deployable branch carrying the site under /me.

Split out because the deploy target is a repo this one does not own: jaceho.github.io holds the
2011-2016 blog, and the personal site is meant to sit beside it, not replace it.
The path is /me, not /about — upstream already has about/index.md (the theme's 2016 demo page),
which Jekyll renders to /about/index.html. See the collision guard in main().
"""
import os
import subprocess
import sys
import pathlib

REPO = "https://github.com/JaceHo/jaceho.github.io.git"
BRANCH = os.environ.get("SITE_BRANCH", "me-site")
# Env-overridable so the collision guard below can be proven on the path that actually collides.
DEST = os.environ.get("SITE_DEST", "me")
SRC = pathlib.Path(__file__).resolve().parent / "dist"
WORK = pathlib.Path(__file__).resolve().parent / ".publish-workspace"
PAGES = ["index.html", "writing.html", "work.html", "contact.html", "style.css"]


def sh(*cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout.strip() or r.stderr.strip(), file=sys.stderr)
        raise SystemExit(f"command failed: {' '.join(cmd)}")
    return r.stdout.strip()


def main() -> int:
    if not SRC.exists():
        raise SystemExit("no dist/ — run build.py first")
    seed = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if not WORK.exists():
        if seed and (seed / ".git").exists():
            # A passed seed wins: github's git port is blocked on this Mac and trying it first
            # costs 75s of timeout before the fallback would run anyway.
            sh("git", "clone", "--quiet", str(seed), str(WORK))
        else:
            sh("git", "clone", "--quiet", REPO, str(WORK))
    else:
        try:
            sh("git", "fetch", "--quiet", "origin", cwd=WORK)
        except SystemExit:
            print("fetch failed (network); building the branch from what is already local")
    def has(ref):
        return subprocess.run(["git", "rev-parse", "--verify", "-q", ref], cwd=WORK,
                              capture_output=True).returncode == 0

    # The Pages source is master/main on the upstream repo. origin/HEAD is not trusted here:
    # a seed clone whose HEAD happens to sit on a work branch would otherwise be taken as the base.
    candidates = ["master", "main"]
    try:
        head = sh("git", "rev-parse", "--abbrev-ref", "origin/HEAD", cwd=WORK).replace("origin/", "")
        if head and head != BRANCH:
            candidates.insert(0, head)
    except SystemExit:
        pass
    base = next((c for c in candidates if has(f"origin/{c}") or has(c)), "")
    if not base:
        raise SystemExit(f"cannot identify the Pages source branch among {candidates}")
    start = f"origin/{base}" if has(f"origin/{base}") else base
    sh("git", "checkout", "-q", "-B", BRANCH, start, cwd=WORK)
    # Do not write where the theme already renders a page. Upstream carries about/index.md (the 2016
    # HPSTR theme demo), which Jekyll renders to /about/index.html — the exact URL a static
    # about/index.html would be served at, leaving the winner to Jekyll's write order.
    clash = []
    for f in PAGES:
        stem = (WORK / DEST / f).with_suffix("")
        for ext in (".md", ".markdown", ".html"):
            other = stem.with_suffix(ext)
            if other.name != f and other.exists():
                clash.append(str(other.relative_to(WORK)))
    if clash:
        raise SystemExit(f"refusing to publish into /{DEST}: upstream already renders "
                         f"{sorted(set(clash))} to the same URLs — choose another DEST, or delete "
                         f"those pages deliberately (that is a public-repo change and needs Jace's ruling)")
    (WORK / DEST).mkdir(exist_ok=True)
    for f in PAGES:
        (WORK / DEST / f).write_bytes((SRC / f).read_bytes())
    for name in PAGES:
        p = WORK / DEST / name
        if p.suffix == ".html":
            t = p.read_text(encoding="utf-8")
            t = t.replace('href="style.css"', f'href="/{DEST}/style.css"')
            for n in PAGES:
                t = t.replace(f'href="{n}"', f'href="/{DEST}/{n}"')
            p.write_text(t, encoding="utf-8")
    sh("git", "add", DEST, cwd=WORK)
    if sh("git", "status", "--porcelain", cwd=WORK):
        sh("git", "commit", "-q", "-m", f"{DEST}: 个人站 4 页（根相对链接，Jekyll 直传不编译）", cwd=WORK)
    diff = sh("git", "diff", "--stat", f"{start}...{BRANCH}", cwd=WORK)
    print(f"branch {BRANCH} ready in {WORK}  (site will live at /{DEST}/)")
    print(f"  live URL after a push to {base}: https://jaceho.github.io/{DEST}/")
    print(f"  with the CNAME restored:         http://blog.scalingworld.com/{DEST}/")
    print(f"{diff}\n")
    print("NOT pushed. Publishing is a public action — with a green light, run:")
    print(f"  git -C {WORK} push -u origin {BRANCH}   # then set Pages source, or")
    print(f"  git -C {WORK} push origin {BRANCH}:{base}   # live immediately")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
