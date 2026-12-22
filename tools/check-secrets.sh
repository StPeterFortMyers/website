#!/usr/bin/env bash
# check-secrets.sh — refuse to let tokens, keys or passwords into the repository.
#
#   tools/check-secrets.sh            scan every file tracked by git (what CI runs)
#   tools/check-secrets.sh PATH...    scan these files or folders
#   git log -p | tools/check-secrets.sh -     scan text on stdin (e.g. a repository's whole history before importing it)
#
# Exit 0 = nothing found; 1 = something that looks like a secret (each hit is printed, the secret itself masked).
# A false alarm can be silenced by putting  check-secrets: allow  on the same line.
set -euo pipefail

PATTERNS=(
  '-----BEGIN [A-Z ]*PRIVATE KEY-----'            # SSH / TLS private keys
  'gh[pousr]_[A-Za-z0-9]{30,}'                    # GitHub tokens
  'github_pat_[A-Za-z0-9_]{40,}'                  # GitHub fine-grained tokens
  'sk-ant-[A-Za-z0-9_-]{20,}'                     # Anthropic / Claude Code tokens
  '[sr]k_(live|test)_[A-Za-z0-9]{16,}'            # Stripe secret and restricted keys (pk_ is public)
  'AKIA[0-9A-Z]{16}'                              # AWS access keys
  '[0-9]{8,10}:AA[A-Za-z0-9_-]{30,}'              # Telegram bot tokens
  'GOCSPX-[A-Za-z0-9_-]{20,}'                     # Google OAuth client secrets
  '1//0[A-Za-z0-9_-]{30,}'                        # Google refresh tokens
  'ya29\.[A-Za-z0-9_-]{30,}'                      # Google access tokens
  '\b[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}\b'   # YouTube stream keys
  '(TUNNEL_SERVICE_TOKEN_SECRET|CF_ACCESS_CLIENT_SECRET|client_secret|bot_token|password|passwd|api_key|apikey|secret_key|stream_key)["'"'"' ]*[:=][ ]*["'"'"'][^"'"'"'$<{ ]{12,}["'"'"']'
)
RE=$(IFS='|'; echo "${PATTERNS[*]}")

scan() {
  grep -E -n -I -H --color=never -e "$RE" "$@" 2>/dev/null | grep -v 'check-secrets: allow' || true
}

if [[ ${1:-} == "-" ]]; then
  hits=$(grep -E -n -I --color=never -e "$RE" - | grep -v 'check-secrets: allow' || true)
elif (($#)); then
  hits=$(scan -r "$@")
else
  cd "$(git rev-parse --show-toplevel)"
  mapfile -t files < <(git ls-files | grep -v -e '^tools/check-secrets.sh$' -e '^tools/secrets-allowlist.txt$')
  ((${#files[@]})) || { echo "check-secrets: no files"; exit 0; }
  hits=$(scan "${files[@]}")
fi

# Reviewed false alarms in code we don't want to edit: tools/secrets-allowlist.txt,
# one per line:  <path><TAB><text that appears on the flagged line>
ALLOW="$(git rev-parse --show-toplevel 2>/dev/null || echo .)/tools/secrets-allowlist.txt"
if [[ -n $hits && -f $ALLOW ]]; then
  while IFS=$'\t' read -r apath atext; do
    [[ -z $apath || $apath == \#* ]] && continue
    hits=$(printf '%s\n' "$hits" | awk -v p="$apath" -v t="$atext" 'index($0, p ":") == 1 && index($0, t) { next } { print }')
  done < "$ALLOW"
  hits=$(printf '%s' "$hits" | sed '/^$/d')
fi

if [[ -n $hits ]]; then
  echo "check-secrets: possible secrets found at (file:line; values not shown):" >&2
  printf '%s\n' "$hits" | awk -F: '{ if (NF>2 && $2 ~ /^[0-9]+$/) print "  " $1 ":" $2; else print "  line " $1 }' >&2
  echo "Remove them (and rotate any real secret), or mark a false alarm with  check-secrets: allow" >&2
  exit 1
fi
echo "check-secrets: nothing found"
