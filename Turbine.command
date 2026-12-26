#!/bin/bash
# Turbine: install, update, change variant or uninstall, for one app or all of them.
#
#   Turbine.command                        open the menu (or double-click it on a Mac)
#   Turbine.command install                install for every app found on this machine
#   Turbine.command update                 fetch the latest files for the apps that have it
#   Turbine.command variant subsonic       switch Claude Code and Terminal.app to a variant
#   Turbine.command status                 show what is installed
#   Turbine.command uninstall              remove Turbine and put your old settings back
#
# Options:
#   --only zed,claude    work on these apps only, or on "all" of them:
#                        zed claude xcode terminal iterm2 ghostty warp
#   --apply              install: also switch Claude Code and Terminal.app to Turbine
#   --variant NAME       hypersonic | supersonic | subsonic (default: the one in use, or supersonic)
#   --no-auto            install: skip the daily update
#   --ref REF            install from another branch or tag
#
# Every download is checked against the SHA-256 list in ports/manifest.txt, and
# nothing is replaced until all of them match. Claude Code settings are backed
# up before each change. Zed's settings are never edited. Runs on the bash 3.2
# that macOS ships.
set -euo pipefail

# >>> written by build/build_theme.py from build/tokens.py. Do not edit by hand.
TOKENS="bg surface elevated border text muted flame violet blue ice straw copper rose green amber red"
palette() {
  case "$1" in
    hypersonic) C_bg=000000 C_surface=0F0F12 C_elevated=18181B C_border=242428 C_text=DDDAD5 C_muted=92939B C_flame=FF803D C_violet=AE88F2 C_blue=7BBFFF C_ice=99E1F8 C_straw=ECD583 C_copper=F4A671 C_rose=E7809E C_green=6FD395 C_amber=FCBA43 C_red=F95B57 ;;
    supersonic) C_bg=16171A C_surface=1E1E22 C_elevated=26272B C_border=2F2F34 C_text=E4E1DB C_muted=999BA3 C_flame=FF803D C_violet=AE88F2 C_blue=7BBFFF C_ice=99E1F8 C_straw=ECD583 C_copper=F4A671 C_rose=E7809E C_green=6FD395 C_amber=FCBA43 C_red=F95B57 ;;
    subsonic) C_bg=F7F8F9 C_surface=EEEEF1 C_elevated=FFFFFF C_border=DCDDE1 C_text=24252C C_muted=5C5D67 C_flame=BE4400 C_violet=5620A6 C_blue=006CC3 C_ice=005D6A C_straw=8C6A00 C_copper=773200 C_rose=AA0F4D C_green=037441 C_amber=935D00 C_red=C4111A ;;
  esac
}
# <<<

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
SCRIPT_PATH="$APP_DIR/Turbine.command"
LOG_FILE="$STATE_DIR/update.log"
SELF="${BASH_SOURCE[0]:-}"

ACTION=""
AUTO=1
APPLY=0
VARIANT=""
ONLY=""
LOCAL=""     # a checkout to install from, when this file sits in one
WORK=""      # temporary folder
JOB=0        # 1 inside the menu's background job
JOB_PID=""   # that job, while it runs
UI=0         # 1 while the menu owns the screen
FAILED=0

# ---------------------------------------------------------------- messages
# Second argument: detail for the command line that the menu has no room for.
say()  { if [ "$JOB" = 1 ]; then printf '>%s\n' "$1"; else printf '\033[38;5;208m▸\033[0m %s\n' "$1${2:+: $2}"; fi; }
ok()   { if [ "$JOB" = 1 ]; then printf '+%s\n' "$1"; else printf '\033[1;32m✓\033[0m %s\n' "$1${2:+: $2}"; fi; }
warn() { if [ "$JOB" = 1 ]; then printf '!%s\n' "$1"; else printf '\033[1;33m!\033[0m %s\n' "$1" >&2; fi; }
fail() { FAILED=1; if [ "$JOB" = 1 ]; then printf 'x%s\n' "$1"; else printf '\033[1;31m✗\033[0m %s\n' "$1" >&2; fi; }
die()  { fail "$1"; exit 1; }

is_mac() { [ "$(uname -s)" = "Darwin" ]; }
work_dir() { [ -n "$WORK" ] || WORK="$(mktemp -d "${TMPDIR:-/tmp}/turbine.XXXXXX")"; }
leave() {
  [ "$UI" = 0 ] || ui_close
  if [ -n "$JOB_PID" ]; then
    kill "$JOB_PID" 2>/dev/null || true; wait "$JOB_PID" 2>/dev/null || true
    warn "Stopped part way. Run it again to finish."
  fi
  [ -z "$WORK" ] || rm -rf "$WORK"
}

have_python() {  # /usr/bin/python3 on a Mac is only a prompt until the developer tools exist
  command -v python3 >/dev/null 2>&1 || return 1
  if is_mac && [ "$(command -v python3)" = /usr/bin/python3 ]; then xcode-select -p >/dev/null 2>&1; fi
}

fetch() {  # fetch <repo path> <destination>
  if [ -n "$LOCAL" ]; then cp "$LOCAL/$1" "$2"; return; fi
  local path url
  path="$(printf '%s' "$1" | sed 's/ /%20/g')"
  url="${TURBINE_BASE_URL:-https://raw.githubusercontent.com/$REPO/$REF}/$path"
  if command -v curl >/dev/null 2>&1; then curl -fsSL --retry 3 --retry-delay 2 -o "$2" "$url" 2>/dev/null
  elif command -v wget >/dev/null 2>&1; then wget -q -O "$2" "$url"
  else die "Turbine needs curl or wget"; fi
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
    *) die "unknown variant '$1' (hypersonic, supersonic or subsonic)" ;;
  esac
}

# ---------------------------------------------------------------- apps
app_name() {
  case "$1" in
    zed) echo "Zed" ;; claude) echo "Claude Code" ;; xcode) echo "Xcode" ;; terminal) echo "Terminal" ;;
    iterm2) echo "iTerm2" ;; ghostty) echo "Ghostty" ;; warp) echo "Warp" ;;
  esac
}

app_dir() {  # where each app reads themes from
  case "$1" in
    zed)      echo "$CONFIG_HOME/zed/themes" ;;
    claude)   echo "$CLAUDE_HOME/themes" ;;
    xcode)    echo "$HOME/Library/Developer/Xcode/UserData/FontAndColorThemes" ;;
    ghostty)  echo "$CONFIG_HOME/ghostty/themes" ;;
    warp)     echo "$HOME/.warp/themes" ;;
    terminal) echo "$APP_DIR/terminal" ;;   # imported by switch_terminal
    iterm2)   echo "$APP_DIR/iterm2" ;;     # imported from iTerm2's settings
  esac
}

fits_os() { case "$1" in xcode|terminal|iterm2) is_mac ;; esac; }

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

theme_files() {  # files Turbine put there, matched by name
  find "$(app_dir "$1")" -maxdepth 1 -type f \( -iname 'turbine.json' -o -iname 'turbine[-_ ]*sonic*' \) 2>/dev/null || true
}

is_installed() { [ -n "$(theme_files "$1")" ]; }

selected() {  # the apps to work on, one per line
  local a
  if [ "$ONLY" = all ]; then
    for a in $APPS; do if fits_os "$a"; then echo "$a"; fi; done
  elif [ -n "$ONLY" ]; then
    for a in $(printf '%s' "$ONLY" | tr ',' ' '); do
      case " $APPS " in *" $a "*) ;; *) die "unknown app '$a' (one of: $APPS)" ;; esac
      fits_os "$a" || die "$(app_name "$a") needs macOS"
      echo "$a"
    done
  elif [ "$ACTION" = install ]; then
    for a in $APPS; do if has_app "$a"; then echo "$a"; fi; done
  else
    for a in $APPS; do if is_installed "$a"; then echo "$a"; fi; done
  fi
}

chose() { case " $CHOSEN " in *" $1 "*) return 0 ;; *) return 1 ;; esac; }

# ---------------------------------------------------------------- files
# Download and verify everything first, then move it into place.
sync_files() {
  local sum app path dest name last="" n=0
  work_dir; mkdir -p "$STATE_DIR"; rm -rf "$WORK/stage"; mkdir -p "$WORK/stage"
  if ! fetch ports/manifest.txt "$WORK/manifest"; then
    # The branch this was installed from may have been merged and deleted.
    [ "$ACTION" = update ] && [ "$REF" != main ] || die "could not reach $REPO ($REF)"
    warn "$REF is gone, using main"
    REF=main; fetch ports/manifest.txt "$WORK/manifest" || die "could not reach $REPO"
    if [ -f "$APP_DIR/env" ]; then printf 'TURBINE_REF=main\n' > "$APP_DIR/env"; fi
  fi
  grep -Eq '^[0-9a-f]{64} zed themes/turbine\.json$' "$WORK/manifest" || die "unexpected file list from $REF"
  : > "$WORK/todo"
  while read -r sum app path; do
    chose "$app" || continue
    if [ "$app" != "$last" ]; then say "Checking $(app_name "$app")"; last="$app"; fi
    name="$(basename "$path")"; dest="$(app_dir "$app")/$name"
    if [ -f "$dest" ] && [ "$(sha256 "$dest")" = "$sum" ]; then continue; fi
    fetch "$path" "$WORK/stage/$app-$name" || die "could not download $path. Nothing was changed."
    [ "$(sha256 "$WORK/stage/$app-$name")" = "$sum" ] || die "checksum mismatch in $path. Nothing was changed; try again in a few minutes."
    printf '%s %s\n' "$app" "$name" >> "$WORK/todo"
  done < "$WORK/manifest"
  while read -r app name; do
    dest="$(app_dir "$app")"; mkdir -p "$dest"
    mv -f "$WORK/stage/$app-$name" "$dest/$name"; chmod 0644 "$dest/$name"
    n=$((n + 1))
  done < "$WORK/todo"
  printf '%s %s from %s, %s file(s) changed\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$ACTION" "${LOCAL:-$REF}" "$n" >> "$LOG_FILE"
  for app in $CHOSEN; do ok "$(app_name "$app")" "$(app_dir "$app")"; done
  if [ "$n" -eq 0 ]; then ok "Already up to date"; else ok "$n file$([ "$n" = 1 ] || echo s) updated"; fi
}

# ---------------------------------------------------------------- daily update
store_script() {  # the schedule runs this local copy, never code from the network
  mkdir -p "$APP_DIR"
  if [ -n "$SELF" ] && [ -f "$SELF" ]; then
    [ "$SELF" -ef "$SCRIPT_PATH" ] || cp -f "$SELF" "$SCRIPT_PATH"
  else
    fetch Turbine.command "$SCRIPT_PATH" || die "could not download Turbine.command for the daily update"
  fi
  chmod 0755 "$SCRIPT_PATH"
  printf 'TURBINE_REF=%s\n' "$REF" > "$APP_DIR/env"
}

other_cron_jobs() { { crontab -l 2>/dev/null || true; } | { grep -v '# turbine-theme' || true; }; }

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
  <key>EnvironmentVariables</key><dict><key>PATH</key><string>/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin</string></dict>
  <key>StartInterval</key><integer>86400</integer>
  <key>StandardOutPath</key><string>$LOG_FILE</string>
  <key>StandardErrorPath</key><string>$LOG_FILE</string>
</dict></plist>
EOF
    launchctl unload "$plist" >/dev/null 2>&1 || true
    launchctl load -w "$plist" >/dev/null 2>&1 || warn "The daily update will start at your next login"
    ok "Daily update on" "launchd"
  elif command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
    local unit_dir="$CONFIG_HOME/systemd/user"
    mkdir -p "$unit_dir"
    cat > "$unit_dir/turbine-theme.service" <<EOF
[Unit]
Description=Update the Turbine theme suite

[Service]
Type=oneshot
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
    systemctl --user enable --now turbine-theme.timer >/dev/null 2>&1
    ok "Daily update on" "systemd user timer"
  elif command -v crontab >/dev/null 2>&1; then
    local others line="17 9 * * * /bin/bash \"$SCRIPT_PATH\" update >> \"$LOG_FILE\" 2>&1 # turbine-theme"
    others="$(other_cron_jobs)"
    printf '%s\n' ${others:+"$others"} "$line" | crontab -
    ok "Daily update on" "cron, 09:17"
  else
    warn "No scheduler here, so choose Update now and then"
    return
  fi
  rm -f "$APP_DIR/turbine.sh" "$APP_DIR/only"     # left by the 1.x installer
}

unschedule() {
  local plist="$HOME/Library/LaunchAgents/$LABEL.plist" unit_dir="$CONFIG_HOME/systemd/user" found=0 others
  if is_mac && [ -f "$plist" ]; then
    launchctl unload "$plist" >/dev/null 2>&1 || true; rm -f "$plist"; found=1
  fi
  if [ -f "$unit_dir/turbine-theme.timer" ]; then
    systemctl --user disable --now turbine-theme.timer >/dev/null 2>&1 || true
    rm -f "$unit_dir/turbine-theme.timer" "$unit_dir/turbine-theme.service"
    systemctl --user daemon-reload >/dev/null 2>&1 || true; found=1
  fi
  if command -v crontab >/dev/null 2>&1 && crontab -l 2>/dev/null | grep -q '# turbine-theme'; then
    others="$(other_cron_jobs)"
    if [ -n "$others" ]; then printf '%s\n' "$others" | crontab -; else crontab -r; fi
    found=1
  fi
  if [ "$found" = 1 ]; then ok "Daily update off"; fi
}

# ---------------------------------------------------------------- switching on and off
# settings.json gains `theme` and `spinnerVerbs`; what they held before is kept
# in $APP_DIR so that uninstalling can put it back.
claude_settings() {  # claude_settings on|off
  python3 - "$1" "$CLAUDE_HOME/settings.json" "$APP_DIR/claude-before.json" "custom:turbine-$VARIANT" "$WORK/verbs.json" <<'PY'
import json, os, shutil, sys, time
mode, path, state, theme, verbs = sys.argv[1:]

def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)

def save(p, data):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")

settings = {}
if os.path.exists(path):
    try:
        settings = load(path)
    except ValueError:
        sys.exit(3)
    if not isinstance(settings, dict):
        sys.exit(3)
try:
    kept = load(state)
except (OSError, ValueError):
    kept = {}
ours = str(settings.get("theme", "")).startswith("custom:turbine-")
new = dict(settings)
if mode == "on":
    spinner = load(verbs)["spinnerVerbs"]
    if not ours or not kept:
        kept = {"before": {} if ours else {k: settings[k] for k in ("theme", "spinnerVerbs") if k in settings}}
    kept["verbs"] = spinner
    os.makedirs(os.path.dirname(state), exist_ok=True)
    save(state, kept)
    new.update(theme=theme, spinnerVerbs=spinner)
else:  # only undo what is still ours
    before = kept.get("before", {})
    for key, mine in (("theme", ours), ("spinnerVerbs", "verbs" in kept and settings.get("spinnerVerbs") == kept["verbs"])):
        if mine:
            new.pop(key, None)
            if key in before:
                new[key] = before[key]
if new != settings:
    real = os.path.realpath(path)          # a symlink into a dotfiles folder stays a symlink
    if os.path.exists(real):
        shutil.copy2(real, f"{path}.before-turbine-{time.strftime('%Y%m%d-%H%M%S')}")
    tmp = real + ".turbine-tmp"
    save(tmp, new)
    if os.path.exists(real):
        shutil.copymode(real, tmp)
    os.replace(tmp, real)
PY
}

switch_claude() {
  if ! have_python; then
    warn "Claude Code: no Python here, so run /theme in it and pick $(title "$VARIANT")"; return
  fi
  work_dir
  fetch ports/claude-code/spinner-verbs.json "$WORK/verbs.json" || { fail "could not download the spinner verbs"; return; }
  if claude_settings on; then ok "Claude Code: $(title "$VARIANT")"
  else fail "Claude Code: settings.json is not valid JSON, so it was left alone"; fi
}

terminal_default() {
  # Inside Terminal, ask it directly so the change is immediate. From any other
  # app that would stop at a "wants to control Terminal" prompt.
  if [ "${TERM_PROGRAM:-}" = Apple_Terminal ]; then
    osascript -e 'on run argv' -e 'with timeout of 10 seconds' -e 'tell application "Terminal"' \
      -e 'set default settings to settings set (item 1 of argv)' \
      -e 'set startup settings to settings set (item 1 of argv)' \
      -e 'end tell' -e 'end timeout' -e 'end run' "$1" >/dev/null 2>&1 || true
  fi
  defaults write com.apple.Terminal "Default Window Settings" -string "$1" &&
    defaults write com.apple.Terminal "Startup Window Settings" -string "$1"
}

terminal_holds() {  # Terminal saves its own settings as it starts, over ours: write again until it stays
  local held=0 _
  for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
    sleep 1
    if [ "$(defaults read com.apple.Terminal "Default Window Settings" 2>/dev/null || true)" = "$1" ]; then
      held=$((held + 1)); [ "$held" -lt 3 ] || return 0
    else held=0; terminal_default "$1" || return 1; fi
  done
  return 1
}

switch_terminal() {
  local name before; name="$(title "$VARIANT")"
  before="$(defaults read com.apple.Terminal "Default Window Settings" 2>/dev/null || echo Basic)"
  case "$before" in Turbine*) ;; *) printf '%s\n' "$before" > "$APP_DIR/terminal-before" ;; esac
  if open "$(app_dir terminal)/$name.terminal" && sleep 1 && terminal_default "$name" && terminal_holds "$name"; then ok "Terminal: $name"
  else fail "Terminal: could not switch it. Open $name.terminal from $(app_dir terminal)"; fi
}

switch_on() {
  if chose claude && is_installed claude; then switch_claude; fi
  if chose terminal && is_installed terminal; then switch_terminal; fi
}

switch_off() {  # switch_off <app>
  case "$1" in
    claude)
      grep -qs 'custom:turbine-' "$CLAUDE_HOME/settings.json" || [ -f "$APP_DIR/claude-before.json" ] || return 0
      if have_python && { work_dir; claude_settings off; }; then ok "Claude Code settings put back"
      else warn "Claude Code still names Turbine. Run /theme there, and remove spinnerVerbs from its settings.json"; fi
      rm -f "$APP_DIR/claude-before.json" ;;
    terminal)
      case "$(defaults read com.apple.Terminal "Default Window Settings" 2>/dev/null || true)" in
        Turbine*)
          if terminal_default "$(cat "$APP_DIR/terminal-before" 2>/dev/null || echo Basic)"; then ok "Terminal profile put back"
          else warn "Terminal still opens with Turbine. Change it in Settings > Profiles"; fi ;;
      esac
      rm -f "$APP_DIR/terminal-before"
      warn "Terminal keeps the imported profiles. Remove them in Settings > Profiles" ;;
  esac
}

# ---------------------------------------------------------------- actions
do_install() {
  sync_files
  if [ "$AUTO" = 1 ]; then store_script; schedule; fi
  if [ "$APPLY" = 1 ]; then switch_on; fi
}

do_update() {
  [ -n "$CHOSEN" ] || die "Turbine is not installed yet"
  sync_files
}

do_variant() {
  [ -n "$CHOSEN" ] || die "Turbine is not installed yet"
  switch_on
  chose claude || chose terminal || say "Pick $(title "$VARIANT") in each app"
}

do_uninstall() {
  local a left=""
  for a in $CHOSEN; do
    switch_off "$a"
    theme_files "$a" | while IFS= read -r f; do rm -f "$f"; done
    ok "$(app_name "$a") removed"
  done
  for a in $APPS; do if is_installed "$a"; then left="$left $a"; fi; done
  if [ -z "$left" ]; then
    unschedule
    rm -rf "$APP_DIR" "$STATE_DIR"
    ok "Turbine is uninstalled"
  fi
}

status() {
  local a found=0
  for a in $APPS; do
    if is_installed "$a"; then ok "$(app_name "$a")" "$(app_dir "$a")"; found=1; fi
  done
  [ "$found" = 1 ] || say "Turbine is not installed"
  if [ -f "$SCRIPT_PATH" ]; then ok "Daily update" "$SCRIPT_PATH ($(cut -d= -f2 "$APP_DIR/env" 2>/dev/null || echo "$REF"))"; fi
  if [ -f "$LOG_FILE" ]; then say "Last activity:"; tail -n 3 "$LOG_FILE" | sed 's/^/    /'; fi
}

next_steps() {
  local name dark a; name="$(title "$VARIANT")"; dark="$name"
  [ "$VARIANT" != subsonic ] || dark="Turbine Supersonic"
  printf '\n  Switch it on:\n'
  for a in $CHOSEN; do
    case "$a" in
      zed)      printf '    Zed          theme selector, or in settings.json:\n'
                printf '                   "theme": { "mode": "system", "light": "Turbine Subsonic", "dark": "%s" }\n' "$dark" ;;
      claude)   [ "$APPLY" = 1 ] || echo "    Claude Code  run /theme, or install with --apply to get the aviation spinner too" ;;
      xcode)    echo "    Xcode        restart it, then Settings > Themes > $name" ;;
      terminal) [ "$APPLY" = 1 ] || echo "    Terminal     $SCRIPT_PATH variant $VARIANT" ;;
      iterm2)   echo "    iTerm2       Settings > Profiles > Colors > Color Presets > Import, from $(app_dir iterm2)" ;;
      ghostty)  echo "    Ghostty      theme = light:Turbine Subsonic,dark:$dark" ;;
      warp)     echo "    Warp         Settings > Appearance > Themes" ;;
    esac
  done
  if [ "$AUTO" = 1 ]; then printf '\n  Open this menu again:  %q\n' "$SCRIPT_PATH"; fi
  printf '\n'
}

# ================================================================ the menu
# 78 x 21 cells, so it fits the 80 x 24 window a Mac opens by default: the
# rotor on the left, a 42-cell panel on the right. Narrower windows lose the rotor.
P=32; FRAMES=8; PW=42; PH=21

# The rotor is drawn, not stored: a small shader in awk, two pixels per cell.
# shellcheck disable=SC2016
ART='
function clamp(x){ return x<0?0:(x>1?1:x) }
function ramp(t,  i,k){ t=clamp(t); for(i=1;i<NS-1&&t>S[i];i++); k=(t-S[i-1])/(S[i]-S[i-1])
  cr=SR[i-1]+(SR[i]-SR[i-1])*k; cg=SG[i-1]+(SG[i]-SG[i-1])*k; cb=SB[i-1]+(SB[i]-SB[i-1])*k }
function shade(u,v,  r,a,t,k,s,l,p,w,g){
  r=sqrt(u*u+v*v); if(r>1){ cr=BR;cg=BG;cb=BB; return }
  a=atan2(v,u); l=.62+.50*cos(a+2.2)                       # the light stays still while the blades turn
  if(r>.945){ g=70+150*l*l; cr=g*.98;cg=g*.96;cb=g; return }
  if(r<.27){                                               # the flame, swirling the other way
    t=r/.27; g=1+.13*t*cos(3*a+3*t+TAU*phase); cr=(255-50*t*t*t)*g; cg=(196-128*exp(.75*log(t+.001)))*g; cb=(112-100*t)*g; if(!TC){ cb=0; if(cr<222) cr=222 } return }
  if(r<.325){ g=40+150*l*l; cr=g*1.05;cg=g*(TC?.80:1.05);cb=g*(TC?.72:1.05); return }
  cr=9;cg=9;cb=13; if(r>.925) return
  t=(r-.325)/.60; k=a-rot-SW*exp(1.05*log(t+.0001))+TR; p=TAU/7; k=k+20*p; k=k-p*int(k/p)
  w=(LD+TR)*(1-exp(1.9*log(t+.0001))); if(k>w||w<=0) return
  s=k/w; ramp(t*.98+.10*(s-.5)); g=(.28+.80*exp(.7*log(sin(3.14159*clamp(.12+.80*s))+.0001)))*(.60+.60*l)
  cr*=g;cg*=g;cb*=g }
function pixel(x,y,  i,j,r,g,b){ r=g=b=0
  for(i=0;i<AA;i++) for(j=0;j<AA;j++){ shade((x+(i+.5)/AA)/P*2-1,(y+(j+.5)/AA)/P*2-1); r+=cr;g+=cg;b+=cb }
  i=AA*AA; return code(r/i,g/i,b/i) }
function byte(x){ x=int(x+.5); return x<0?0:(x>255?255:x) }
function lv(x){ return x<48?0:(x<115?1:int((x-35)/40)) }
function code(r,g,b,  k,i,j,m,n,d,e){ r=byte(r);g=byte(g);b=byte(b)
  if(r==BR&&g==BG&&b==BB) return BGC
  if(TC) return "2;" r ";" g ";" b
  if(r>g&&g>b&&b<.55*g){ b=0; if(r<150) g=0 } else if(b>1.6*r&&b>1.6*g&&g<75) g=0   # hold the hue: nearest is salmon, olive or teal
  k=int(r/5) " " int(g/5) " " int(b/5); if(k in C) return C[k]
  i=lv(r);j=lv(g);m=lv(b); d=(r-Q[i])^2+(g-Q[j])^2+(b-Q[m])^2; n=int(((r+g+b)/3-3)/10); if(n<0)n=0; if(n>23)n=23
  e=8+10*n; e=(r-e)^2+(g-e)^2+(b-e)^2; return C[k]="5;" (e<=d?232+n:16+36*i+6*j+m) }
function rgb(h,out,  i,d){ for(i=0;i<3;i++){ d=substr(h,2*i+1,2); out[i]=16*(index("0123456789ABCDEF",substr(d,1,1))-1)+index("0123456789ABCDEF",substr(d,2,1))-1 } }
function tint(t,g,  i){ t=clamp(t)*5; i=int(t); if(i>4)i=4; t-=i; return code((W[i,0]+(W[i+1,0]-W[i,0])*t)*g,(W[i,1]+(W[i+1,1]-W[i,1])*t)*g,(W[i,2]+(W[i+1,2]-W[i,2])*t)*g) }
function rotor(  f,x,y,o,lf,lb,t1,b1){
  SW=1.15; LD=.42; TR=.30; NS=6
  split("0 .22 .46 .66 .84 1",z," "); for(i=1;i<=NS;i++)S[i-1]=z[i]; split("168 70 58 146 222 248",z," "); for(i=1;i<=NS;i++)SR[i-1]=z[i]
  split("218 146 90 96 138 200",z," "); for(i=1;i<=NS;i++)SG[i-1]=z[i]; split("250 242 222 222 116 116",z," "); for(i=1;i<=NS;i++)SB[i-1]=z[i]
  for(f=0;f<FRAMES;f++){ phase=f/FRAMES; rot=phase*TAU/7; o=""
    for(y=0;y<P;y+=2){ lf="";lb=""
      for(x=0;x<P;x++){ t1=pixel(x,y); b1=pixel(x,y+1)
        if(b1!=lb){ o=o "\033[48;" b1 "m"; lb=b1 } if(t1==b1) o=o " "; else { if(t1!=lf){ o=o "\033[38;" t1 "m"; lf=t1 } o=o "▀" } }
      o=o "\033[" P "D\033[B" }
    print o } }
function word(  i,c,x,y,w,g,n,r,o,a,b){
  g["T"]="11111 00100 00100 00100 00100 00100"; g["U"]="10001 10001 10001 10001 10001 01110"; g["R"]="11110 10001 10001 11110 10010 10001"
  g["B"]="11110 10001 11110 10001 10001 11110"; g["I"]="1 1 1 1 1 1"; g["N"]="10001 11001 10101 10101 10011 10001"; g["E"]="1111 1000 1110 1000 1000 1111"
  for(i=1;i<=7;i++){ split(g[substr("TURBINE",i,1)],r," "); w=length(r[1]); for(y=1;y<=6;y++) for(c=1;c<=w;c++) if(substr(r[y],c,1)=="1") px[n+c-1,y-1]=1; n+=w+2 }
  n-=2
  for(y=0;y<6;y+=2){ o=""; for(x=0;x<n;x++){ a=((x,y) in px); b=((x,y+1) in px)
    if(!a&&!b) o=o "\033[48;" BGC "m "; else o=o "\033[38;" (a?tint(x/(n-1),1.04-.05*y):BGC) "m\033[48;" (b?tint(x/(n-1),.99-.05*y):BGC) "m▀" }
    print o }
  o=""; for(x=0;x<PW;x++) o=o tint(x/(PW-1),1) " "; print o }
BEGIN{ TAU=6.2831853; AA=3; rgb(BGHEX,z); BR=z[0];BG=z[1];BB=z[2]; Q[0]=0;Q[1]=95;Q[2]=135;Q[3]=175;Q[4]=215;Q[5]=255
  if(MODE=="rotor") rotor(); else { split(HEAT,h," "); for(i=0;i<6;i++){ rgb(h[i+1],z); for(j=0;j<3;j++) W[i,j]=z[j] } word() } }'

VERBS="Spooling up|Lighting the burners|Climbing out|Bleeding air|Going supersonic|Cleaning up the flaps|Trimming the rotor|Holding short|Balancing the fan|Checking the EGT"

term_code() {  # hex -> SGR colour arguments in REPLY
  local r=$((16#${1:0:2})) g=$((16#${1:2:2})) b=$((16#${1:4:2})) i j m n d e
  if [ "$TC" = 1 ]; then REPLY="2;$r;$g;$b"; return; fi
  if [ "$r" -gt "$g" ] && [ "$g" -gt "$b" ] && [ $((b * 20)) -lt $((g * 11)) ]; then b=0; fi     # orange, not salmon
  i=$(( r<48 ? 0 : (r<115 ? 1 : (r-35)/40) )); j=$(( g<48 ? 0 : (g<115 ? 1 : (g-35)/40) )); m=$(( b<48 ? 0 : (b<115 ? 1 : (b-35)/40) ))
  local ri=$(( i ? 55+40*i : 0 )) gi=$(( j ? 55+40*j : 0 )) bi=$(( m ? 55+40*m : 0 ))
  d=$(( (r-ri)*(r-ri) + (g-gi)*(g-gi) + (b-bi)*(b-bi) ))
  n=$(( ((r+g+b)/3 - 3) / 10 )); n=$(( n<0 ? 0 : (n>23 ? 23 : n) )); e=$(( 8+10*n ))
  e=$(( (r-e)*(r-e) + (g-e)*(g-e) + (b-e)*(b-e) ))
  REPLY="5;$(( e<=d ? 232+n : 16+36*i+6*j+m ))"
}

load_theme() {  # colours for one variant, then its artwork
  local name hex heat i line
  palette "$1"; heat=""
  for name in $TOKENS; do
    hex="C_$name"; hex="${!hex}"
    if [ "$MONO" = 1 ]; then printf -v "F_$name" '%s' ''; printf -v "B_$name" '%s' '' 
    else term_code "$hex"; printf -v "F_$name" '\033[38;%sm' "$REPLY"; printf -v "B_$name" '\033[48;%sm' "$REPLY"; fi
  done
  [ "$1" != subsonic ] || B_elevated="$B_surface"     # on white, "raised" has to be darker
  WORD=(); HEAT=(); FR=()
  if [ "$MONO" = 0 ]; then
    term_code "$C_bg"
    for name in ice blue violet rose copper flame; do hex="C_$name"; heat="$heat ${!hex}"; done
    awk -v MODE=word -v PW=$PW -v TC="$TC" -v BGHEX="$C_bg" -v BGC="$REPLY" -v HEAT="$heat" "$ART" > "$WORK/word"
    i=0; while IFS= read -r line; do WORD[i]="$line"; i=$((i + 1)); done < "$WORK/word"
    # shellcheck disable=SC2206
    HEAT=(${WORD[3]})
    if [ "$ROTOR" = 1 ]; then
      [ -s "$WORK/rotor-$1" ] || awk -v MODE=rotor -v P=$P -v FRAMES=$FRAMES -v TC="$TC" -v BGHEX="$C_bg" -v BGC="$REPLY" "$ART" > "$WORK/rotor-$1"
      i=0; while IFS= read -r line; do FR[i]="$line"; i=$((i + 1)); done < "$WORK/rotor-$1"
    fi
  fi
  SHOWN="$1"
}

layout() {
  local size; size="$(stty size <&3 2>/dev/null || echo 24 80)"
  ROWS="${size% *}"; COLS="${size#* }"
  [ "$ROWS" -gt 0 ] 2>/dev/null || { ROWS=24; COLS=80; }
  ROTOR=0; if [ "$MONO" = 0 ] && [ "$COLS" -ge 78 ]; then ROTOR=1; fi
  OY=$(( (ROWS - PH) / 2 + 1 )); [ "$OY" -ge 1 ] || OY=1
  if [ "$ROTOR" = 1 ]; then OX=$(( (COLS - 78) / 2 + 1 )); PX=$((OX + P + 4)); else PX=$(( (COLS - PW) / 2 + 1 )); OX=$PX; fi
  SMALL=0; if [ "$COLS" -lt "$PW" ] || [ "$ROWS" -lt "$PH" ]; then SMALL=1; fi
}

ui_open() {
  UI=1; work_dir
  set +e     # one failed redraw must not end the menu; jobs turn this back on
  exec 3</dev/tty 4>/dev/tty
  MONO=0; [ -z "${NO_COLOR:-}" ] || MONO=1
  TC=0
  case "${COLORTERM:-}" in *truecolor*|*24bit*) TC=1 ;; esac
  case "${TERM_PROGRAM:-}" in iTerm.app|ghostty|WarpTerminal|zed|vscode) TC=1 ;; esac
  SAVED_TTY="$(stty -g <&3)"
  stty -echo -icanon min 0 time 0 <&3
  printf '\033[?1049h\033[?25l\033]0;Turbine\007' >&4
  trap 'RESIZED=1' WINCH
  trap 'exit 130' INT TERM HUP
  trap '' TSTP
  PEND=""; RESIZED=0; ROLL=0; FRAME=0; PACE=""
  layout; load_theme "$VARIANT"; paint_canvas
}

ui_close() {
  UI=0
  printf '\033[0m\033[?25h\033[?1049l' >&4 2>/dev/null || true
  stty "$SAVED_TTY" <&3 2>/dev/null || true
}

emit() {  # On macOS a helper process that ends mid-write interrupts it. Drawing again is harmless.
  local tries=0
  until printf '\033[?2026h%s\033[?2026l' "$1" 2>/dev/null >&4; do
    tries=$((tries + 1)); [ "$tries" -lt 20 ] || return 0
  done
}

paint_canvas() {  # in spaces: not every terminal clears to the current background
  local r=1 blank all; printf -v blank '%*s' "$COLS" ''
  all="$B_bg$F_text"$'\033[2J'
  while [ "$r" -le "$ROWS" ]; do all="$all"$'\033['"$r;1H$blank"; r=$((r + 1)); done
  emit "$all"; DIRTY=1; paint_rotor
}

paint_rotor() {
  if [ "$ROTOR" = 1 ] && [ "$SMALL" = 0 ]; then
    emit $'\033['"$((OY + 2));${OX}H${FR[$FRAME]}"
  fi
}

# Panel drawing: everything for one screen is collected in OUT and printed once.
BLANK="                                          "
put()   { printf -v REPLY '\033[%d;%dH%s' "$((OY + $1))" "$((PX + $2))" "$3"; OUT="$OUT$REPLY"; }     # put ROW COL TEXT
row()   { put "$1" 0 "${3:-$B_bg}$BLANK"; put "$1" "${4:-0}" "$F_text$2"; }                            # row ROW TEXT [BG] [COL]
clear_panel() { local r=0; while [ "$r" -lt "$PH" ]; do put "$r" 0 "$B_bg$BLANK"; r=$((r + 1)); done; }
flush() { emit "$OUT$B_bg$F_text"; OUT=""; }
bold()  { REPLY=$'\033[1m'"$1"$'\033[22m'; }

head_line() {  # head_line TITLE [NOTE]
  bold "$1"; row 0 "$REPLY"
  if [ -n "${2:-}" ]; then put 0 $((PW - ${#2})) "$F_muted$2"; fi
  heat_rule 1 $PW
}

heat_rule() {  # a line that runs through the oxide colours; $2 cells of it lit
  local i=0 s=""
  while [ "$i" -lt "$PW" ]; do
    if [ "$i" -ge "$2" ]; then s="$s$F_border"; elif [ "$MONO" = 0 ]; then s="$s"$'\033['"38;${HEAT[$i]}m"; fi
    if [ "$i" -ge "$2" ] && [ "$MONO" = 1 ]; then s="$s "; else s="${s}━"; fi
    i=$((i + 1))
  done
  row "$1" "$s"
}

hints() { row 20 "$F_muted$1"; }

help_text() {  # wrapped to two rows
  local r=17 line
  row 17 ""; row 18 ""
  while IFS= read -r line; do row $r "$F_muted$line"; r=$((r + 1)); [ $r -le 18 ] || break; done < <(printf '%s\n' "$1" | fold -s -w $PW)
}

item() {  # item ROW FOCUSED LABEL NOTE [LABEL_COL]
  if [ "$2" = 1 ]; then
    bold "$3"; row "$1" "$REPLY" "$B_elevated" "${5:-2}"; put "$1" 0 "${F_flame}▌"
  else row "$1" "$3" "" "${5:-2}"; fi
  if [ -n "$4" ]; then put "$1" $((PW - ${#4} - 1)) "$F_muted$4"; fi
}

box() { if [ "$1" = 1 ]; then REPLY="${F_flame}■"; else REPLY="${F_muted}□"; fi; }

button() {  # button ROW FOCUSED LABEL COLOUR_BG
  local pad=$(( (PW - ${#3}) / 2 ))
  if [ "$2" = 1 ]; then
    if [ "$MONO" = 1 ]; then bold "[ $3 ]"; row "$1" "$REPLY" "" $((pad - 2)); else bold "$3"; row "$1" "$F_bg$REPLY" "$4" "$pad"; fi
  else row "$1" "$3" "$B_elevated" "$pad"; fi
}

spin() { ROLL=$((ROLL + $1)); [ "$ROLL" -le 28 ] || ROLL=28; [ "$ROLL" -ge -28 ] || ROLL=-28; }

pace() { [ "$PACE" = "$1" ] || { stty min 0 time "$1" <&3; PACE="$1"; }; }

step_rotor() {  # one frame towards rest, easing out
  local d=$(( ROLL < 0 ? -1 : 1 )) n=$(( ROLL < 0 ? -ROLL : ROLL ))
  ROLL=$((ROLL - d)); FRAME=$(( (FRAME + d + FRAMES) % FRAMES )); paint_rotor
  case "$n" in 1) sleep 0.11 ;; 2) sleep 0.08 ;; 3) sleep 0.06 ;; *) sleep 0.04 ;; esac
}

read_tty() { REPLY="$(dd bs=64 count=1 <&3 2>/dev/null; printf x)"; REPLY="${REPLY%x}"; }

read_key() {  # next key in KEY, or nothing after a short wait
  KEY=""
  if [ "$RESIZED" = 1 ]; then RESIZED=0; layout; load_theme "$SHOWN"; paint_canvas; return; fi
  if [ -z "$PEND" ]; then
    if [ "$ROLL" -ne 0 ] && [ "$ROTOR" = 1 ]; then pace 0; else ROLL=0; pace 3; fi
    read_tty; PEND="$REPLY"
  fi
  while :; do  # the rest of an arrow key can arrive a moment after its first byte
    case "$PEND" in
      $'\033') pace 3 ;;                      # or it really was Esc
      $'\033['|$'\033O') pace 10 ;;
      *) break ;;
    esac
    read_tty; [ -n "$REPLY" ] || break
    PEND="$PEND$REPLY"
  done
  case "$PEND" in
    '') if [ "$ROLL" -ne 0 ]; then step_rotor; fi; return ;;
    $'\033['[ABCD]*|$'\033O'[ABCD]*)
      case "${PEND:2:1}" in A) KEY=up ;; B) KEY=down ;; C) KEY=right ;; D) KEY=left ;; esac; PEND="${PEND:3}" ;;
    $'\033['*) PEND="" ;;
    $'\033'*) KEY=back; PEND="${PEND:1}" ;;
    $'\r'*|$'\n'*) KEY=enter; PEND="${PEND:1}" ;;
    ' '*) KEY=space; PEND="${PEND:1}" ;;
    *) KEY="${PEND:0:1}"; PEND="${PEND:1}"
       case "$KEY" in k|K) KEY=up ;; j|J) KEY=down ;; h|H) KEY=left ;; l|L) KEY=right ;; q|Q) KEY=q ;; a|A) KEY=a ;; $'\177'|$'\b') KEY=back ;; esac ;;
  esac
}

pick() {  # pick COUNT DRAW: moves SEL, returns on any other key
  while :; do
    if [ "$DIRTY" = 1 ]; then
      DIRTY=0
      if [ "$SMALL" = 1 ]; then emit $'\033[2J\033['"HMake this window at least $PW by $PH."
      else OUT=""; "$2"; flush; fi
    fi
    read_key
    case "$KEY" in
      '')   ;;
      up)   SEL=$(( (SEL + $1 - 1) % $1 )); spin -4; DIRTY=1 ;;
      down) SEL=$(( (SEL + 1) % $1 )); spin 4; DIRTY=1 ;;
      *)    DIRTY=1; return 0 ;;
    esac
  done
}

refresh() {  # what is on this machine, asked once per screen change
  local a
  HERE=""; FOUND=""; ON=""
  for a in $APPS; do
    fits_os "$a" || continue
    HERE="$HERE $a"
    if has_app "$a"; then FOUND="$FOUND $a"; fi
    if is_installed "$a"; then ON="$ON $a"; fi
  done
}

in_list() { case " $2 " in *" $1 "*) return 0 ;; *) return 1 ;; esac; }
count() { REPLY=$#; }

# -------- main menu
draw_main() {
  local i=0 name note names="" a
  clear_panel
  if [ "$MONO" = 1 ]; then bold "T U R B I N E"; put 1 0 "$F_text$REPLY"
  else for i in 0 1 2; do put $i 0 "${WORD[$i]}"; done; fi
  put 4 0 "$B_bg${F_muted}Heat-tinted titanium for every app you own"
  i=0
  while [ "$i" -lt 5 ]; do
    case "$i" in
      0) name="Install"; note="one app, or all of them" ;;
      1) name="Update"; note="fetch the latest files" ;;
      2) name="Change variant"; note="black, graphite, white" ;;
      3) name="Uninstall"; note="puts your settings back" ;;
      4) name="Quit"; note="" ;;
    esac
    item $((6 + i)) $(( SEL == i )) "$name" "$note"; i=$((i + 1))
  done
  if [ -n "$ON" ]; then
    for a in $ON; do names="$names${names:+, }$(app_name "$a")"; done
    row 13 "${F_green}● ${F_text}Installed"; i=14
    while IFS= read -r a; do put $i 2 "$F_muted$a"; i=$((i + 1)); done < <(printf '%s\n' "$names" | fold -s -w $((PW - 2)))
    if [ -f "$LOG_FILE" ]; then a="$(tail -n 1 "$LOG_FILE" | cut -c1-10)"; put $i 2 "${F_muted}Last checked $a"; fi
  else row 13 "${F_muted}○ Not installed yet"; fi
  hints "↑↓ move   ⏎ choose   q quit"
}

main_menu() {
  SEL=0; refresh; spin 28; DIRTY=1
  while :; do
    pick 5 draw_main
    case "$KEY" in
      q|back) return ;;
      enter|space|right)
        local at="$SEL"
        case "$SEL" in 0) install_menu ;; 1) update_now ;; 2) variant_menu ;; 3) uninstall_menu ;; 4) return ;; esac
        SEL="$at"; refresh; DIRTY=1 ;;
    esac
  done
}

# -------- app list, shared by install and uninstall
toggle_app() {  # rebuild TICKED in list order
  local a new=""
  for a in $LIST; do
    if [ "$a" = "$1" ]; then in_list "$a" "$TICKED" || new="$new $a"; else in_list "$a" "$TICKED" && new="$new $a"; fi
  done
  TICKED="$new"
}

toggle_all() { local a n; count $LIST; n=$REPLY; count $TICKED; if [ "$REPLY" = "$n" ]; then TICKED=""; else TICKED="$LIST"; fi; }

draw_apps() {  # rows 2 onwards: "All apps", then one row each
  local a i=0 n t note
  count $LIST; n=$REPLY; count $TICKED; t=$REPLY
  box $(( t == n )); note="$REPLY"
  item 2 $(( SEL == 0 )) "All apps" "$t of $n" 4; put 2 2 "$note"
  for a in $LIST; do
    i=$((i + 1))
    if [ "$SCREEN" = uninstall ]; then note=""
    elif in_list "$a" "$ON"; then note="installed"; elif in_list "$a" "$FOUND"; then note="found"; else note="not found"; fi
    item $((2 + i)) $(( SEL == i )) "$(app_name "$a")" "$note" 6
    if in_list "$a" "$TICKED"; then box 1; else box 0; fi; put $((2 + i)) 4 "$REPLY"
  done
}

nth() { shift "$1"; REPLY="$1"; }   # nth N list...

# -------- install
draw_install() {
  local n v help from="${REF##*/}"
  clear_panel; count $LIST; n=$REPLY
  if [ -n "$LOCAL" ]; then from="this folder"; else from="GitHub, ${from:0:20}"; fi
  head_line "Install" "from $from"
  draw_apps
  v="$(title "$VARIANT")"; v="${v#Turbine }"
  item 11 $(( SEL == n + 1 )) "Variant" ""; put 11 $((PW - ${#v} - 5)) "${F_flame}‹ $F_text$v$F_flame ›"
  item 12 $(( SEL == n + 2 )) "Switch it on now" "" 4; box "$APPLY"; put 12 2 "$REPLY"
  item 13 $(( SEL == n + 3 )) "Update every day" "" 4; box "$AUTO"; put 13 2 "$REPLY"
  count $TICKED
  case "$REPLY" in 0) v="Choose at least one app" ;; 1) v="Install for 1 app" ;; *) v="Install for $REPLY apps" ;; esac
  button 15 $(( SEL == n + 4 )) "$v" "$B_flame"
  case $((SEL - n)) in
    1) help="Left and right change it. This window shows the colours as you go." ;;
    2) help="Selects Turbine in Claude Code and Terminal. Your settings are backed up." ;;
    3) help="Checks once a day for the apps that have Turbine." ;;
    4) help="Zed, Xcode and the others need one click from you. The next screen says where." ;;
    *) if [ "$SEL" = 0 ]; then help="Every app on this list, or none."; else nth "$SEL" $LIST; help="$(app_dir "$REPLY")"; help="${help/#$HOME/~}"; fi ;;
  esac
  help_text "$help"
  hints "↑↓ move   space select   esc back"
}

cycle_variant() {
  case "$VARIANT$1" in
    hypersonicright|subsonicleft) VARIANT=supersonic ;; supersonicright|hypersonicleft) VARIANT=subsonic ;; *) VARIANT=hypersonic ;;
  esac
  load_theme "$VARIANT"; paint_canvas; spin 8
}

install_menu() {
  local n
  SCREEN=install; LIST="$HERE"; TICKED="$FOUND"; APPLY=1; AUTO=1
  count $LIST; n=$REPLY; SEL=$((n + 4)); DIRTY=1
  while :; do
    pick $((n + 5)) draw_install
    case "$KEY" in
      q|back) return ;;
      a) toggle_all ;;
      left|right) if [ "$SEL" = $((n + 1)) ]; then cycle_variant "$KEY"; fi ;;
      enter|space)
        case $((SEL - n)) in
          1) cycle_variant right ;;
          2) APPLY=$((1 - APPLY)) ;;
          3) AUTO=$((1 - AUTO)) ;;
          4) [ -n "$TICKED" ] || continue
             ACTION=install; CHOSEN="${TICKED# }"
             count $CHOSEN; run_job "Installing" $((2 * REPLY + 3)) do_install
             STEPS="$(next_steps)"
             if [ "$RC" = 0 ]; then show_result "Cruising" draw_installed; else show_result "Flameout" draw_log; fi
             return ;;
          *) if [ "$SEL" = 0 ]; then toggle_all; else nth "$SEL" $LIST; toggle_app "$REPLY"; fi ;;
        esac ;;
    esac
  done
}

draw_installed() {
  local a r=3 text
  for a in $CHOSEN; do
    case "$a" in
      zed)      text="pick it in theme selector" ;;
      claude)   if [ "$APPLY" = 1 ]; then text="on, restart it if open"; else text="run /theme"; fi ;;
      xcode)    text="restart, Settings, Themes" ;;
      terminal) if [ "$APPLY" = 1 ]; then text="on, in new windows"; else text="use Change variant"; fi ;;
      iterm2)   text="import a colour preset" ;;
      ghostty)  text="set theme in its config" ;;
      warp)     text="Settings, Appearance" ;;
    esac
    row $r "${F_green}✓ $F_text$(app_name "$a")"; put $r 15 "$F_muted$text"; r=$((r + 1))
  done
  r=$((r + 1))
  while IFS= read -r a; do row $r "$F_amber! $F_text$a"; r=$((r + 1)); done < <(grep '^!' "$WORK/log" | cut -c2-42 || true)
  help_text "The exact steps for each app are printed in the terminal when you quit."
}

# -------- update
update_now() {
  if [ -z "$ON" ]; then notice "Nothing to update" "Turbine is not installed yet. Choose Install first."; return; fi
  ACTION=update; CHOSEN="${ON# }"
  local was="$LOCAL"; LOCAL=""          # an update always means the published files
  count $CHOSEN; run_job "Updating" $((2 * REPLY + 1)) do_update
  LOCAL="$was"
  if [ "$RC" = 0 ]; then show_result "Up to date" draw_log; else show_result "Flameout" draw_log; fi
}

# -------- variant
draw_variant() {
  local i=0 name note
  clear_panel; head_line "Change variant"
  for name in hypersonic supersonic subsonic; do
    case $name in hypersonic) note="true black, OLED" ;; supersonic) note="graphite, the default" ;; subsonic) note="white, for daylight" ;; esac
    name="$(title $name)"; item $((3 + i)) $(( SEL == i )) "${name#Turbine }" "$note"; i=$((i + 1))
  done
  for i in 7 8 9 10 11 12 13 14 15; do row $i "" "$B_surface"; done
  put 8  2 "$B_surface$F_muted// Idle to full thrust, no hot start"
  put 9  2 "${F_violet}fn$F_blue spool$F_text(rotor: &${F_ice}Rotor$F_text) {"
  put 10 4 "${F_violet}let$F_text n2 = rotor.${F_blue}rpm$F_text() / ${F_copper}16_100$F_text;"
  put 11 4 "${F_violet}if$F_text n2 > ${F_copper}0.62$F_text {"
  put 12 6 "${F_blue}log$F_text($F_straw\"light off\"$F_text);${F_flame}▏"
  put 13 4 "$F_text}"
  put 14 2 "}"
  help_text "Switches Claude Code and Terminal. In other apps, pick the same name."
  hints "↑↓ preview   ⏎ switch   esc back"
}

variant_menu() {
  local was
  if [ -z "$ON" ]; then notice "Nothing to switch" "Turbine is not installed yet. Choose Install first."; return; fi
  case "$VARIANT" in hypersonic) SEL=0 ;; supersonic) SEL=1 ;; subsonic) SEL=2 ;; esac
  DIRTY=1
  while :; do
    was="$SHOWN"
    pick_variant
    case "$KEY" in
      q|back) if [ "$SHOWN" != "$VARIANT" ]; then load_theme "$VARIANT"; paint_canvas; fi; return ;;
      enter|space)
        VARIANT="$SHOWN"; ACTION=variant; CHOSEN="${ON# }"
        run_job "Switching" 2 do_variant
        [ -z "$STEPS" ] || STEPS="$(APPLY=1; next_steps)"
        if [ "$RC" = 0 ]; then show_result "Switched" draw_log; else show_result "Flameout" draw_log; fi
        return ;;
    esac
    [ "$SHOWN" = "$was" ] || paint_canvas
  done
}

pick_variant() {  # like pick, but moving also recolours the window
  while :; do
    if [ "$DIRTY" = 1 ]; then
      DIRTY=0
      if [ "$SMALL" = 1 ]; then emit $'\033[2J\033['"HMake this window at least $PW by $PH."
      else OUT=""; draw_variant; flush; fi
    fi
    read_key
    case "$KEY" in
      '') ;;
      up|left|down|right)
        case "$KEY" in up|left) SEL=$(( (SEL + 2) % 3 )); spin -8 ;; *) SEL=$(( (SEL + 1) % 3 )); spin 8 ;; esac
        nth $((SEL + 1)) hypersonic supersonic subsonic; load_theme "$REPLY"; paint_canvas ;;
      *) return ;;
    esac
  done
}

# -------- uninstall
draw_uninstall() {
  local n v
  clear_panel; count $LIST; n=$REPLY
  head_line "Uninstall"
  draw_apps
  count $TICKED
  case "$REPLY" in 0) v="Choose at least one app" ;; 1) v="Uninstall from 1 app" ;; *) v="Uninstall from $REPLY apps" ;; esac
  button 15 $(( SEL == n + 1 )) "$v" "$B_red"
  if [ "$REPLY" = "$n" ]; then help_text "Also stops the daily update. Claude Code and Terminal get their old settings back."
  else help_text "The other apps keep Turbine and its daily update."; fi
  hints "↑↓ move   space select   esc back"
}

uninstall_menu() {
  local n
  if [ -z "$ON" ]; then notice "Nothing to uninstall" "Turbine is not installed for any app."; return; fi
  SCREEN=uninstall; LIST="$ON"; TICKED="$ON"; SEL=0; DIRTY=1
  count $LIST; n=$REPLY
  while :; do
    pick $((n + 2)) draw_uninstall
    case "$KEY" in
      q|back) return ;;
      a) toggle_all ;;
      enter|space)
        if [ "$SEL" = 0 ]; then toggle_all
        elif [ "$SEL" -le "$n" ]; then nth "$SEL" $LIST; toggle_app "$REPLY"
        elif [ -n "$TICKED" ]; then
          ACTION=uninstall; CHOSEN="${TICKED# }"; STEPS=""
          count $CHOSEN; run_job "Shutting down" $((REPLY + 3)) do_uninstall
          if [ "$RC" = 0 ]; then show_result "Engine off" draw_log; else show_result "Flameout" draw_log; fi
          return
        fi ;;
    esac
  done
}

# -------- running a job, and its result
log_rows() {  # the last $1 rows of the log, wrapped, from row 5
  local r=5 line mark
  while IFS= read -r line; do
    mark="${line:0:1}"; line="${line:1}"
    case "$mark" in
      +) line="${F_green}✓ $F_text$line" ;; '!') line="$F_amber! $F_text$line" ;;
      x) line="${F_red}✗ $F_text$line" ;; '>') line="${F_flame}› $F_muted$line" ;; *) line="  $F_text$line" ;;
    esac
    row $r "$line"; r=$((r + 1))
  done < <(sed 's/^\(.\)/\1/' "$WORK/log" | awk -v W=$((PW - 2)) '
    { m=substr($0,1,1); s=substr($0,2); while(length(s)>W){ i=W+1; while(i>1&&substr(s,i,1)!=" ")i--; if(i==1)i=W; print m substr(s,1,i); s=substr(s,i+1); m=" " } print m s }' | tail -n "$1")
}

run_job() {  # run_job TITLE STEPS FUNCTION: work in the background while the rotor turns
  local pid n=0 lit=0 want=0 lines verb running=1
  : > "$WORK/log"; rm -f "$WORK/exit"
  ( set -e; trap - WINCH INT TERM HUP; trap 'echo $? > "$WORK/exit"' EXIT
    JOB=1; JOB_PID=""; UI=0; "$3"; exit "$FAILED" ) > "$WORK/log" 2>&1 3<&- 4>&- &
  pid=$!; JOB_PID=$pid
  OUT=""; clear_panel; flush; pace 0
  while [ "$running" = 1 ] || [ "$lit" -lt "$PW" ]; do
    if [ -s "$WORK/exit" ] || ! kill -0 "$pid" 2>/dev/null; then running=0; fi
    if [ "$RESIZED" = 1 ]; then RESIZED=0; layout; load_theme "$SHOWN"; paint_canvas; fi
    if [ $((n % 3)) = 0 ] && [ "$SMALL" = 0 ]; then
      lines="$(wc -l < "$WORK/log")"; want=$(( lines * PW / $2 )); [ "$want" -lt $((PW - 2)) ] || want=$((PW - 2))
      [ "$running" = 1 ] || want=$PW
      lit=$(( lit + (want - lit + 2) / 3 )); [ "$lit" -le "$PW" ] || lit=$PW
      OUT=""; bold "$1"; row 0 "$REPLY"; heat_rule 1 "$lit"
      verb="$(printf '%s' "$VERBS" | cut -d'|' -f$(( n / 24 % 10 + 1 )))"; row 3 "$F_muted${verb}…"
      log_rows 12; flush
    fi
    FRAME=$(( (FRAME + 1) % FRAMES )); paint_rotor; n=$((n + 1)); sleep 0.03
  done
  wait "$pid" 2>/dev/null
  RC="$(cat "$WORK/exit" 2>/dev/null)"; RC="${RC:-1}"
  if [ "$RC" != 0 ] && ! grep -q '^x' "$WORK/log"; then echo "xStopped early. Nothing else was changed; run it again." >> "$WORK/log"; fi
  JOB_PID=""
  refresh
}

draw_log() { log_rows 13; }

show_result() {  # show_result TITLE DRAW: until a key is pressed
  RESULT="$1"; BODY="$2"; SEL=0; ROLL=0; spin 14; DIRTY=1
  while :; do
    pick 1 draw_result
    case "$KEY" in q) quit ;; enter|space|back|left) return ;; esac
  done
}

draw_result() {
  clear_panel
  if [ "$RC" = 0 ]; then head_line "$RESULT"; else bold "$RESULT"; row 0 "$F_red$REPLY"; heat_rule 1 0; fi
  "$BODY"
  hints "⏎ back to the menu   q quit"
}

quit() {  # back to the normal screen, with the steps for what was just installed
  ui_close
  if [ -n "$STEPS" ]; then printf '%s\n\n' "$STEPS"; fi
  exit 0
}

notice() { RC=0; NOTICE="$2"; show_result "$1" draw_notice; }
draw_notice() { local r=4 line; while IFS= read -r line; do row $r "$line"; r=$((r + 1)); done < <(printf '%s\n' "$NOTICE" | fold -s -w $PW); }

# ---------------------------------------------------------------- main
usage() {
  if [ -f "$SELF" ]; then sed -n '2,/^set -euo/{/^set -euo/!p;}' "$SELF" | sed 's/^# \{0,1\}//'
  else echo "Usage: Turbine.command [install | update | variant NAME | status | uninstall] [--only APPS] [--apply] [--variant NAME] [--no-auto] [--ref REF]"; fi
}

main() {
  local ref_given="${TURBINE_REF:-}${TURBINE_BASE_URL:-}" dir
  while [ $# -gt 0 ]; do
    case "$1" in
      install|update|status|uninstall|variant) ACTION="$1" ;;
      hypersonic|supersonic|subsonic) VARIANT="$1" ;;
      --no-auto) AUTO=0 ;;
      --apply) APPLY=1 ;;
      --only) shift; ONLY="${1:-}"; [ -n "$ONLY" ] || die "--only needs a value" ;;
      --ref) shift; REF="${1:-}"; ref_given=1; [ -n "$REF" ] || die "--ref needs a value" ;;
      --variant) shift; VARIANT="${1:-}" ;;
      -h|--help) usage; exit 0 ;;
      *) die "unknown argument '$1' (try --help)" ;;
    esac
    shift
  done
  [ -n "$VARIANT" ] || VARIANT="$(grep -os 'custom:turbine-[a-z]*sonic' "$CLAUDE_HOME/settings.json" | sed 's/.*-//;q' || true)"
  [ -n "$VARIANT" ] || VARIANT=supersonic
  title "$VARIANT" >/dev/null
  trap leave EXIT
  if [ -z "$ref_given" ] && [ -f "$APP_DIR/env" ]; then REF="$(cut -d= -f2 "$APP_DIR/env")"; fi
  if [ -z "$ref_given" ] && [ -f "$SELF" ] && [ "$ACTION" != update ]; then
    dir="$(cd "$(dirname "$SELF")" && pwd)"
    if [ -f "$dir/ports/manifest.txt" ]; then LOCAL="$dir"; fi
  fi

  if [ -z "$ACTION" ]; then
    if [ "${TERM:-dumb}" = dumb ] || ! { : </dev/tty; } 2>/dev/null; then
      warn "the menu needs a terminal. Say what to do instead:"; usage; exit 2
    fi
    STEPS=""
    ui_open; main_menu; quit
  fi

  CHOSEN="$(selected | tr '\n' ' ')"; CHOSEN="${CHOSEN% }"
  [ -z "$ONLY" ] || [ -n "$CHOSEN" ] || exit 1
  case "$ACTION" in
    install)
      say "Installing Turbine" "from ${LOCAL:-$REPO@$REF}"
      do_install; next_steps ;;
    update) do_update ;;
    variant) do_variant ;;
    status) status ;;
    uninstall)
      if [ -n "$CHOSEN" ]; then do_uninstall; else say "Turbine is not installed"; unschedule; rm -rf "$APP_DIR" "$STATE_DIR"; fi ;;
  esac
  exit "$FAILED"
}

main "$@"
