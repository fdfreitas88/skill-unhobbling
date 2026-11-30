#!/bin/sh
# Screenshots of docs/demo-report.html (fictional data) with headless Chrome, dark theme, one per tab.
cd "$(dirname "$0")/.." || exit 1
C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
T="${TMPDIR:-/tmp}/shots"; mkdir -p "$T" docs/screenshots
for t in dashboard readiness security register decisions; do
  extra=""; [ "$t" = decisions ] && extra="document.getElementById('rec').click();"
  { cat docs/demo-report.html; printf "<script>document.documentElement.dataset.theme='dark';location.hash='%s';show();%s</script>" "$t" "$extra"; } > "$T/$t.html"
  "$C" --headless=new --disable-gpu --hide-scrollbars --window-size=1280,1000 --virtual-time-budget=5000 \
    --user-data-dir="$T/profile" --screenshot="docs/screenshots/$t.png" "file://$T/$t.html" >/dev/null 2>&1
done
ls -la docs/screenshots
