#!/bin/sh
# Clean-profile OpenCode v2 launcher: isolates ~/.config/opencode plugins/MCP/rules.
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PORT="${OPENCODE_CLEAN_PORT:-}"
if [ -z "$PORT" ]; then
  PORT="$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1]); s.close()')"
fi
GLIBC_LIB="${OPENCODE_GLIBC_LIB:-${PREFIX:+$PREFIX/glibc/lib}}"
LOADER="${GLIBC_LIB:+$GLIBC_LIB/ld-linux-aarch64.so.1}"
TARGET="${OPENCODE_BIN:-$HOME/.opencode/bin/opencode}"
TMP="${TMPDIR:-$(python3 -c 'import tempfile; print(tempfile.gettempdir())')}"
WORK="$(mktemp -d "$TMP/opencode-clean-profile.XXXXXX")"
SERVER_PID=""
cleanup() {
  [ -n "$SERVER_PID" ] && kill "$SERVER_PID" 2>/dev/null || true
  rm -rf "$WORK"
}
trap cleanup EXIT
mkdir -p "$WORK/home/.config" "$WORK/home/.local/share" "$WORK/home/.local/state" "$WORK/home/.cache" "$WORK/config"
export HOME="$WORK/home"
export XDG_CONFIG_HOME="$WORK/home/.config"
export XDG_DATA_HOME="$WORK/home/.local/share"
export XDG_STATE_HOME="$WORK/home/.local/state"
export XDG_CACHE_HOME="$WORK/home/.cache"
export OPENCODE_CONFIG_DIR="$WORK/config"
unset OPENCODE_CONFIG OPENCODE_SERVER_PASSWORD LD_PRELOAD
if [ -n "$GLIBC_LIB" ] && [ -d "$GLIBC_LIB" ] && [ -x "$LOADER" ]; then
  setsid "$LOADER" --library-path "$GLIBC_LIB" "$TARGET" serve --service --port "$PORT" >"$WORK/server.log" 2>&1 < /dev/null &
else
  setsid "$TARGET" serve --service --port "$PORT" >"$WORK/server.log" 2>&1 < /dev/null &
fi
SERVER_PID=$!
for _ in $(seq 1 60); do
  [ -f "$WORK/home/.local/state/opencode/service.json" ] && break
  sleep 0.25
done
if [ ! -f "$WORK/home/.local/state/opencode/service.json" ]; then
  echo "FAIL: isolated OpenCode server did not start (see $WORK/server.log)" >&2
  exit 1
fi
if [ "${1:-}" = "--check" ]; then
  (cd "$ROOT" && timeout 30 opencode reload >/dev/null 2>&1)
  sleep 3
  (cd "$ROOT" && timeout 30 opencode debug config > "$WORK/config.out" 2> "$WORK/config.err")
  (cd "$ROOT" && timeout 30 opencode debug agents > "$WORK/agents.out" 2> "$WORK/agents.err")
  python3 - "$WORK" "$ROOT" <<'PY'
import json,sys,os
w,root=sys.argv[1],sys.argv[2]
cfg=json.load(open(os.path.join(w,'config.out')))
ags=json.load(open(os.path.join(w,'agents.out')))
sdlc=sorted(a['id'] for a in ags if a['id'].startswith('sdlc-'))
egm=sorted(a['id'] for a in ags if a['id'].startswith('egm-'))
cmds=json.loads(__import__('subprocess').check_output(['opencode','api','GET','/api/command','--header',f'x-opencode-directory: {root}'],text=True))['data']
sdlc_cmds=sorted(c['name'] for c in cmds if c['name'].startswith('sdlc'))
aliases=json.load(open(os.path.join(root,'aliases','manifest.json')))['aliases']
print(f"CLEAN_PROFILE: config_docs={len(cfg)} agents_total={len(ags)} sdlc_agents={len(sdlc)} egm_subagents={len(egm)} sdlc_commands={len(sdlc_cmds)} aliases={len(aliases)}")
assert len(sdlc)==11, sdlc
assert len(egm)==6, egm
assert len(sdlc_cmds)==25, sdlc_cmds
assert len(aliases)==56, len(aliases)
PY
  echo "CLEAN_PROFILE: PASS"
  exit 0
fi
exec opencode "$@"
