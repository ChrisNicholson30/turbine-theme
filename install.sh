#!/usr/bin/env bash
# Turbine: install the theme suite and keep it updated.
#
#   curl -fsSL https://raw.githubusercontent.com/chrisnicholson30/turbine-theme/main/install.sh | bash
#
# Commands
#   install      (default) copy the theme into every supported app found here,
#                then register a daily updater
#   apply [v]    select a variant in Claude Code and turn on the aviation spinner
#                (edits ~/.claude/settings.json after backing it up)
#   terminal [v] macOS: import the Terminal.app profile and make it the default
#   update       fetch the latest files; replace only what changed
#   status       show what is installed and when it last updated
#   uninstall    remove the themes, the updater and its schedule
#
# Options
#   --only <apps>    comma-separated: zed,claude,xcode,terminal,iterm2,ghostty,warp
#   --apply          run `apply` straight after install
#   --variant <v>    hypersonic | supersonic (default) | subsonic
#   --no-auto        install without the daily updater
#   --ref <ref>      git branch or tag to fetch from (default: main, or $TURBINE_REF)
#   -h, --help       this text
#
# Zed's settings allow comments, so this script never edits them; it prints the
# snippet to paste. Claude Code's settings change only when you run `apply`.
set -euo pipefail

REPO="chrisnicholson30/turbine-theme"
REF="${TURBINE_REF:-main}"
LABEL="co.cn-design.turbine-theme"
APPS="zed claude xcode terminal iterm2 ghostty warp"

CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
STATE_HOME="${XDG_STATE_HOME:-$HOME/.local/state}"
CLAUDE_HOME="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
APP_DIR="$DATA_HOME/turbine-theme"
STATE_DIR="$STATE_HOME/turbine-theme"
SCRIPT_PATH="$APP_DIR/turbine.sh"
LOG_FILE="$STATE_DIR/update.log"

ACTION="install"
AUTO=1
APPLY=0
VARIANT="supersonic"
ONLY=""
WORK=""

# ---------------------------------------------------------------- helpers
say()  { printf '\033[38;2;255;128;61m▸\033[0m %s\n' "$*"; }
ok()   { printf '\033[1;32m✓\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m!\033[0m %s\n' "$*" >&2; }
die()  { printf '\033[1;31m✗\033[0m %s\n' "$*" >&2; exit 1; }
is_mac() { [ "$(uname -s)" = "Darwin" ]; }
cleanup() { [ -z "$WORK" ] || rm -rf "$WORK"; }
trap cleanup EXIT

fetch() {  # fetch <repo path> <dest>
  local url
  url="https://raw.githubusercontent.com/$REPO/$REF/$(printf '%s' "$1" | sed 's/ /%20/g')"
  [ -z "${TURBINE_BASE_URL:-}" ] || url="$TURBINE_BASE_URL/$(printf '%s' "$1" | sed 's/ /%20/g')"
  if command -v curl >/dev/null 2>&1; then curl -fsSL --retry 3 --retry-delay 2 -o "$2" "$url"
  elif command -v wget >/dev/null 2>&1; then wget -q -O "$2" "$url"
  else die "need curl or wget"; fi
}

sha256() {
  if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | cut -d' ' -f1
  else shasum -a 256 "$1" | cut -d' ' -f1; fi
}

title() {  # supersonic -> Turbine Supersonic
  case "$1" in
    hypersonic) echo "Turbine Hypersonic" ;;
    supersonic) echo "Turbine Supersonic" ;;
    subsonic)   echo "Turbine Subsonic" ;;
    *) die "unknown variant '$1' (hypersonic | supersonic | subsonic)" ;;
  esac
}

# ---------------------------------------------------------------- apps
app_dir() {  # where each app reads themes from
  case "$1" in
    zed)      echo "$CONFIG_HOME/zed/themes" ;;
    claude)   echo "$CLAUDE_HOME/themes" ;;
    xcode)    echo "$HOME/Library/Developer/Xcode/UserData/FontAndColorThemes" ;;
    ghostty)  echo "$CONFIG_HOME/ghostty/themes" ;;
    warp)     echo "$HOME/.warp/themes" ;;
    terminal) echo "$APP_DIR/terminal" ;;   # imported on request, see `terminal`
    iterm2)   echo "$APP_DIR/iterm2" ;;     # imported from iTerm2's settings
  esac
}

has_app() {
  case "$1" in
    zed)      return 0 ;;
    claude)   [ -d "$CLAUDE_HOME" ] || command -v claude >/dev/null 2>&1 ;;
    xcode)    is_mac && { [ -d "$HOME/Library/Developer/Xcode" ] || [ -d /Applications/Xcode.app ]; } ;;
    terminal) is_mac ;;
    iterm2)   is_mac && [ -d /Applications/iTerm.app ] ;;
    ghostty)  [ -d "$CONFIG_HOME/ghostty" ] || [ -d /Applications/Ghostty.app ] || command -v ghostty >/dev/null 2>&1 ;;
    warp)     [ -d "$HOME/.warp" ] || [ -d /Applications/Warp.app ] ;;
  esac
}

selected() {  # the apps to work on, one per line
  local a
  if [ -n "$ONLY" ]; then
    for a in $(printf '%s' "$ONLY" | tr ',' ' '); do
      case " $APPS " in *" $a "*) echo "$a" ;; *) die "unknown app '$a' (one of: $APPS)" ;; esac
    done
  else
    for a in $APPS; do if has_app "$a"; then echo "$a"; fi; done
  fi
}

# Copy every changed file. Nothing lands unless its checksum matches the manifest.
sync_files() {
  mkdir -p "$STATE_DIR"
  WORK="$(mktemp -d "${TMPDIR:-/tmp}/turbine.XXXXXX")"
  fetch ports/manifest.txt "$WORK/manifest" || die "could not reach $REPO@$REF"
  grep -Eq '^[0-9a-f]{64} zed themes/turbine\.json$' "$WORK/manifest" || die "unexpected manifest (ref '$REF' wrong?)"
  local apps changed=0 sum app path dest
  apps=" $(selected | tr '\n' ' ') "
  while read -r sum app path; do
    case "$apps" in *" $app "*) ;; *) continue ;; esac
    dest="$(app_dir "$app")/$(basename "$path")"
    if [ -f "$dest" ] && [ "$(sha256 "$dest")" = "$sum" ]; then continue; fi
    fetch "$path" "$WORK/file" || die "could not download $path"
    [ "$(sha256 "$WORK/file")" = "$sum" ] || die "checksum mismatch for $path; nothing replaced, try again in a few minutes"
    mkdir -p "$(dirname "$dest")"
    mv -f "$WORK/file" "$dest"; chmod 0644 "$dest"
    changed=$((changed + 1))
  done < "$WORK/manifest"
  printf '%s %s from %s, %s file(s) changed\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$ACTION" "$REF" "$changed" >> "$LOG_FILE"
  for app in $apps; do ok "$app: $(app_dir "$app")"; done
  ok "$changed file(s) updated"
}

# ---------------------------------------------------------------- updater
store_script() {  # keep a local copy so the schedule never pipes remote code
  mkdir -p "$APP_DIR"
  if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
    [ "${BASH_SOURCE[0]}" -ef "$SCRIPT_PATH" ] || cp -f "${BASH_SOURCE[0]}" "$SCRIPT_PATH"
  else
    fetch install.sh "$SCRIPT_PATH" || die "could not download install.sh for the updater"
  fi
  chmod 0755 "$SCRIPT_PATH"
  printf 'TURBINE_REF=%s\n' "$REF" > "$APP_DIR/env"
  printf '%s\n' "$ONLY" > "$APP_DIR/only"
}

schedule() {
  if is_mac; then
    local plist="$HOME/Library/LaunchAgents/$LABEL.plist"
    mkdir -p "$HOME/Library/LaunchAgents"
    cat > "$plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array><string>/bin/bash</string><string>$SCRIPT_PATH</string><string>update</string></array>
  <key>EnvironmentVariables</key><dict><key>TURBINE_REF</key><string>$REF</string><key>PATH</key><string>/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin</string></dict>
  <key>StartInterval</key><integer>86400</integer>
  <key>StandardOutPath</key><string>$LOG_FILE</string>
  <key>StandardErrorPath</key><string>$LOG_FILE</string>
</dict></plist>
EOF
    launchctl unload "$plist" >/dev/null 2>&1 || true
    launchctl load -w "$plist" >/dev/null 2>&1 || warn "launchctl could not load the agent; it will load at next login"
    ok "daily updater: launchd"
  elif command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
    local unit_dir="$CONFIG_HOME/systemd/user"
    mkdir -p "$unit_dir"
    cat > "$unit_dir/turbine-theme.service" <<EOF
[Unit]
Description=Update the Turbine theme suite

[Service]
Type=oneshot
Environment=TURBINE_REF=$REF
ExecStart=/bin/bash "$SCRIPT_PATH" update
EOF
    cat > "$unit_dir/turbine-theme.timer" <<EOF
[Unit]
Description=Daily Turbine theme update

[Timer]
OnCalendar=daily
Persistent=true
RandomizedDelaySec=1h

[Install]
WantedBy=timers.target
EOF
    systemctl --user daemon-reload
    systemctl --user enable --now turbine-theme.timer >/dev/null
    ok "daily updater: systemd user timer"
  elif command -v crontab >/dev/null 2>&1; then
    local line="17 9 * * * TURBINE_REF=$REF \"$SCRIPT_PATH\" update >> \"$LOG_FILE\" 2>&1 # turbine-theme"
    ( { crontab -l 2>/dev/null || true; } | { grep -v '# turbine-theme' || true; }; printf '%s\n' "$line" ) | crontab -
    ok "daily updater: cron, 09:17"
  else
    warn "no launchd, systemd or cron found; run '$SCRIPT_PATH update' to update"
  fi
}

unschedule() {
  local plist="$HOME/Library/LaunchAgents/$LABEL.plist" unit_dir="$CONFIG_HOME/systemd/user"
  if is_mac && [ -f "$plist" ]; then
    launchctl unload "$plist" >/dev/null 2>&1 || true; rm -f "$plist"; ok "launchd agent removed"
  fi
  if [ -f "$unit_dir/turbine-theme.timer" ]; then
    systemctl --user disable --now turbine-theme.timer >/dev/null 2>&1 || true
    rm -f "$unit_dir/turbine-theme.timer" "$unit_dir/turbine-theme.service"
    systemctl --user daemon-reload >/dev/null 2>&1 || true; ok "systemd timer removed"
  fi
  if command -v crontab >/dev/null 2>&1 && crontab -l 2>/dev/null | grep -q '# turbine-theme'; then
    crontab -l 2>/dev/null | { grep -v '# turbine-theme' || true; } | crontab -; ok "cron entry removed"
  fi
}

# ---------------------------------------------------------------- apply
apply_claude() {
  title "$VARIANT" >/dev/null
  command -v python3 >/dev/null 2>&1 || die "apply needs python3; or run /theme in Claude Code and pick $(title "$VARIANT")"
  [ -n "$WORK" ] || WORK="$(mktemp -d "${TMPDIR:-/tmp}/turbine.XXXXXX")"
  [ -f "$CLAUDE_HOME/themes/turbine-$VARIANT.json" ] || die "install the Claude Code theme first: $SCRIPT_PATH install --only claude"
  fetch ports/claude-code/spinner-verbs.json "$WORK/verbs.json" || die "could not download the spinner verbs"
  python3 - "$CLAUDE_HOME/settings.json" "$WORK/verbs.json" "custom:turbine-$VARIANT" <<'PY' || die "left $CLAUDE_HOME/settings.json untouched"
import json, os, shutil, sys, time
path, verbs, theme = sys.argv[1:]
settings = {}
if os.path.exists(path):
    try:
        with open(path, encoding="utf-8") as f:
            settings = json.load(f)
    except ValueError as e:
        sys.exit(f"settings.json is not valid JSON ({e})")
    if not isinstance(settings, dict):
        sys.exit("settings.json is not a JSON object")
with open(verbs, encoding="utf-8") as f:
    spinner = json.load(f)["spinnerVerbs"]
new = {**settings, "theme": theme, "spinnerVerbs": spinner}
if new == settings:
    print("  already applied"); sys.exit()
real = os.path.realpath(path)          # keep a dotfiles symlink a symlink
if os.path.exists(real):
    backup = f"{path}.before-turbine-{time.strftime('%Y%m%d-%H%M%S')}"
    shutil.copy2(real, backup); print(f"  backup: {backup}")
tmp = real + ".turbine-tmp"
with open(tmp, "w", encoding="utf-8") as f:
    json.dump(new, f, indent=2, ensure_ascii=False); f.write("\n")
if os.path.exists(real):
    shutil.copymode(real, tmp)
os.replace(tmp, real)
PY
  ok "Claude Code: $(title "$VARIANT") and $(grep -c '^      "' "$WORK/verbs.json") spinner verbs. Restart it if it is running."
}

apply_terminal() {
  is_mac || die "Terminal.app is macOS only"
  local name file; name="$(title "$VARIANT")"; file="$(app_dir terminal)/$name.terminal"
  [ -f "$file" ] || die "not installed yet: run '$SCRIPT_PATH install --only terminal'"
  open "$file"; sleep 1
  defaults write com.apple.Terminal "Default Window Settings" -string "$name"
  defaults write com.apple.Terminal "Startup Window Settings" -string "$name"
  ok "Terminal.app: $name imported and set as default"
}

next_steps() {
  local name a; name="$(title "$VARIANT")"
  printf '\n  Switch it on:\n'
  for a in $(selected); do
    case "$a" in
      zed) cat <<EOF
    Zed          theme selector, or in settings.json:
                   "theme": { "mode": "system", "light": "Turbine Subsonic", "dark": "$( [ "$VARIANT" = subsonic ] && echo "Turbine Supersonic" || echo "$name")" }
EOF
        ;;
      claude)   [ "$APPLY" -eq 1 ] || echo "    Claude Code  $SCRIPT_PATH apply $VARIANT    (theme + aviation spinner), or /theme" ;;
      xcode)    echo "    Xcode        restart it, then Settings > Themes > $name" ;;
      terminal) echo "    Terminal     $SCRIPT_PATH terminal $VARIANT" ;;
      iterm2)   echo "    iTerm2       Settings > Profiles > Colors > Color Presets > Import, from $(app_dir iterm2)" ;;
      ghostty)  echo "    Ghostty      theme = light:Turbine Subsonic,dark:Turbine Supersonic" ;;
      warp)     echo "    Warp         Settings > Appearance > Themes" ;;
    esac
  done
  printf '\n'
}

status() {
  local a n
  for a in $APPS; do
    n="$({ find "$(app_dir "$a")" -maxdepth 1 -iname 'turbine*' -type f 2>/dev/null || true; } | wc -l | tr -d ' ')"
    if [ "$n" -gt 0 ]; then ok "$a: $n file(s) in $(app_dir "$a")"; fi
  done
  if [ -f "$SCRIPT_PATH" ]; then ok "updater: $SCRIPT_PATH (ref $(cut -d= -f2 "$APP_DIR/env" 2>/dev/null || echo "$REF"))"; else warn "no daily updater"; fi
  if [ -f "$LOG_FILE" ]; then say "last activity:"; tail -n 3 "$LOG_FILE" | sed 's/^/    /'; fi
}

uninstall() {
  local a
  unschedule
  for a in $APPS; do  # only files Turbine installed, by name
    find "$(app_dir "$a")" -maxdepth 1 -type f \( -iname 'turbine.json' -o -iname 'turbine[-_ ]*sonic*' \) -exec rm -f {} + 2>/dev/null || true
  done
  rm -rf "$APP_DIR" "$STATE_DIR"
  ok "Turbine uninstalled. Pick another theme in each app."
  if grep -qs 'custom:turbine-' "$CLAUDE_HOME/settings.json"; then
    say "Claude Code still names Turbine: remove \"theme\" and \"spinnerVerbs\" from $CLAUDE_HOME/settings.json, or run /theme"
  fi
}

usage() { sed -n '2,26p' "${BASH_SOURCE[0]:-/dev/null}" 2>/dev/null | sed 's/^# \{0,1\}//'; }

# ---------------------------------------------------------------- main
while [ $# -gt 0 ]; do
  case "$1" in
    install|update|status|uninstall|apply|terminal) ACTION="$1" ;;
    hypersonic|supersonic|subsonic) VARIANT="$1" ;;
    --no-auto) AUTO=0 ;;
    --apply) APPLY=1 ;;
    --only) shift; ONLY="${1:-}"; [ -n "$ONLY" ] || die "--only needs a value" ;;
    --ref) shift; REF="${1:-}"; [ -n "$REF" ] || die "--ref needs a value" ;;
    --variant) shift; VARIANT="${1:-}" ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown argument '$1' (try --help)" ;;
  esac
  shift
done
title "$VARIANT" >/dev/null
case "$ACTION" in install) ;; *)
  if [ -f "$APP_DIR/env" ] && [ -z "${TURBINE_REF:-}" ] && [ "$REF" = main ]; then REF="$(cut -d= -f2 "$APP_DIR/env")"; fi
  if [ -f "$APP_DIR/only" ] && [ -z "$ONLY" ]; then ONLY="$(cat "$APP_DIR/only")"; fi ;;
esac

case "$ACTION" in
  install)
    say "installing Turbine from $REPO@$REF"
    sync_files
    if [ "$AUTO" -eq 1 ]; then store_script; schedule; fi
    if [ "$APPLY" -eq 1 ]; then apply_claude; fi
    next_steps ;;
  update) sync_files ;;
  apply) apply_claude ;;
  terminal) apply_terminal ;;
  status) status ;;
  uninstall) uninstall ;;
esac
