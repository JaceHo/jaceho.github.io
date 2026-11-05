#!/usr/bin/env bash
# Reproduce GitHub Pages' legacy Jekyll build locally.
#
# Why this exists: Pages reports a broken build as the single string
# "Page build failed." with duration 0 and no log, so the only way to tell a
# real content error from a transient GitHub-side failure is to build the same
# tree with the same Jekyll major version locally.
#
#   ./verify_pages.sh               # build what master currently serves
#   ./verify_pages.sh --local       # build the working copy (pre-publish check)
#   ./verify_pages.sh --with-dist   # either of the above, plus dist/ overlaid on me/
#
# Exit 0 = the tree builds. Exit non-zero = real error, printed with --trace.
#
# Local gems (Ruby 2.6 ships with macOS; the pins are what makes it work —
# newer releases of these transitive deps all require Ruby >= 3.0):
#   export GEM_HOME=$HOME/.gem/ruby/2.6.0 GEM_PATH=$HOME/.gem/ruby/2.6.0
#   export PATH=$GEM_HOME/bin:$PATH
#   gem install --user-install ffi:1.15.5 i18n:1.8.11 public_suffix:4.0.7 json:2.6.3 \
#       kramdown:1.17.0 addressable:2.8.7 colorator:1.1.0 em-websocket:0.5.3 \
#       mercenary:0.3.6 pathutil:0.16.2 safe_yaml:1.0.5 --no-document
#   gem install --user-install jekyll:3.9.5 jekyll-paginate:1.1.0 \
#       jekyll-sitemap:1.4.0 jekyll-feed:0.15.1 --no-document

set -euo pipefail

REPO=JaceHo/jaceho.github.io
HERE=$(cd "$(dirname "$0")" && pwd)
SRC="$HERE/.verify-src"
BUILD="$HERE/.build"
LOCAL_TREE="$HERE/.master-src/JaceHo-jaceho.github.io-25f451c"
WITH_DIST=0
LOCAL=0
for arg in "$@"; do
  case $arg in
    --with-dist) WITH_DIST=1 ;;
    --local) LOCAL=1 ;;
    *) echo "unknown flag: $arg" >&2; exit 64 ;;
  esac
done

export GEM_HOME=${GEM_HOME:-$HOME/.gem/ruby/2.6.0}
export GEM_PATH=${GEM_PATH:-$GEM_HOME}
export PATH="$GEM_HOME/bin:$PATH"
# The repo ships a Gemfile that pins jekyll-gist/jekyll-import. Those need a
# modern Ruby, so keep bundler out of the way and load plugins from _config.
export JEKYLL_NO_BUNDLER_REQUIRE=true

command -v jekyll >/dev/null || {
  echo "jekyll not installed — see the gem pins in the header of this script" >&2
  exit 127
}

if [[ $LOCAL -eq 1 ]]; then
  echo "== using working copy =="
  [[ -d $LOCAL_TREE ]] || { echo "missing working copy: $LOCAL_TREE" >&2; exit 1; }
  rm -rf "$BUILD"
  cp -R "$LOCAL_TREE" "$BUILD"
else
  echo "== fetching master tarball =="
  rm -rf "$SRC" "$BUILD"
  mkdir -p "$SRC"
  gh api "repos/$REPO/tarball/master" >"$SRC/master.tar.gz"
  tar -xzf "$SRC/master.tar.gz" -C "$SRC"
  mv "$SRC"/JaceHo-jaceho.github.io-* "$BUILD"
fi

# GitHub's builder runs with the github-pages gem, whose plugin whitelist covers
# jekyll-gist and jekyll-import. Locally we only have the three that matter for
# rendering, so override the plugin list instead of silently failing to load them.
cat >"$BUILD/_config_local.yml" <<'YAML'
# site.url must be blanked: head.html writes "{{ site.url }}/assets/...", and
# _config.yml points at the live domain, so a local preview would silently load
# the PUBLISHED stylesheet — screenshots then show the old skin, not your edit.
url: ""
gems:
  - jekyll-paginate
  - jekyll-sitemap
  - jekyll-feed
plugins:
  - jekyll-paginate
  - jekyll-sitemap
  - jekyll-feed
YAML

if [[ $WITH_DIST -eq 1 ]]; then
  echo "== overlaying dist/ onto me/ =="
  rm -f "$BUILD"/me/*.html "$BUILD"/me/*.css
  cp "$HERE"/dist/index.html "$HERE"/dist/writing.html "$HERE"/dist/work.html \
     "$HERE"/dist/contact.html "$HERE"/dist/style.css "$BUILD"/me/
fi

echo "== jekyll build =="
cd "$BUILD"
jekyll build --config _config.yml,_config_local.yml --trace

echo "== output =="
printf '  pages         %s\n' "$(find _site -name '*.html' | wc -l | tr -d ' ')"
printf '  front picks   %s\n' "$(grep -c 'class="pick-title"' _site/index.html || true)"
printf '  archive rows  %s\n' "$(grep -c 'entry-title' _site/posts/index.html || true)"
printf '  modern.css    %s bytes\n' "$(wc -c <_site/assets/css/modern.css | tr -d ' ')"
echo "OK — tree builds clean"
