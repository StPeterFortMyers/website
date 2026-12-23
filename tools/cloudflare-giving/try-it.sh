#!/usr/bin/env bash
# A private preview of the Give page with the form showing, on this computer only (README.md, step 5).
#   bash try-it.sh TURNSTILE_SITE_KEY        (the public site key, 0x4…; never the secret key)
# Everything it makes is in a folder of its own under data/, which git ignores. Gifts given through it are REAL.
set -euo pipefail
key="${1:-}"
[[ "$key" =~ ^0x4[A-Za-z0-9_-]{15,30}$ ]] || { echo "Give the Turnstile SITE key (public, about 24 characters): bash try-it.sh 0x4…"; exit 1; }
cd "$(dirname "$0")/../.."
here=data/giving-preview
mkdir -p "$here"
[ -x "$here/venv/bin/pip" ] || python3 -m venv "$here/venv"
"$here/venv/bin/pip" install -q -r requirements.txt
rm -rf "$here/data/content-words"; mkdir -p "$here/data/content-words"
cp -r content/stpeter/. "$here/data/content-words/"
"$here/venv/bin/python" - "$here/data" "$key" <<'PY'
import json, sys
from pathlib import Path
data, key = Path(sys.argv[1]), sys.argv[2]
words = data / "content-words" / "home.json"
home = json.loads(words.read_text(encoding="utf-8"))
home["give"]["online"].update(turnstile=key, paused="")
words.write_text(json.dumps(home, ensure_ascii=False, indent=2), encoding="utf-8")
(data / "site.toml").write_text('[site]\nurl = "http://localhost:18790"\nnoindex = true\ncontent = "content-words"\nout = "../out"\n', encoding="utf-8")
PY
echo; echo "Open  http://localhost:18790/give/  in this computer's browser. Ctrl+C here stops it."; echo
SITE_WORK="$PWD/$here" PYTHONPATH=app exec "$here/venv/bin/python" -m sitebuild serve
