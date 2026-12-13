#!/bin/sh
# Install the profiles in this repo into a Hermes instance.
#
# Run it on the machine (or inside the container) where Hermes runs, as the
# user that owns the Hermes data. It needs only a POSIX shell and the `hermes`
# command. INSTALL.md explains what it adds and what the instance must supply.
#
# Usage: scripts/install_profiles.sh [command] [options]
#
# Commands:
#   install   Create each profile that does not exist yet, then run org-setup (default).
#   update    Refresh SOUL.md and the repo's skills in profiles already installed.
#   org-setup Configure the instance so the profiles work as one org on the
#             Kanban board (INSTALL.md, "Org workflow"). Safe to run again.
#   check     Compare installed profiles with this repo and check the org
#             setup; exit 1 on a difference.
#   list      Print each profile name and whether it is installed.
#
# A profile with `install: manual` in its profile.yaml is set up by hand (its
# README says how): every command prints a "manual: not managed" line for it
# and changes nothing in it; check compares its installed SOUL.md with the
# repo's, except the body of the "Voice rules" section (the owner fills that in
# on the instance). Any other `install` value stops the script.
#
# Options:
#   --only "a b c"        Limit the command to these profiles.
#   --model-from NAME     Copy model settings from this existing profile
#                         (default: default).
#   --provider NAME       Set this provider instead of copying. Needs --model.
#   --model NAME          Set this model instead of copying. Needs --provider.
#   --base-url URL        Endpoint for --provider, for a custom endpoint.
#   --no-model            Leave new profiles without a model.
#   --with-credentials    Let Hermes copy the default profile's API keys and
#                         model into each new profile. Use it when the default
#                         profile's model needs a key that new profiles cannot
#                         read, such as the key of a custom endpoint.
#   --no-org-setup        With install: skip org-setup.
#   --workdir PATH        org-setup: absolute path of the shared work directory
#                         where profiles write their output (default: org-work
#                         in the Hermes home, next to the default config.yaml).
#   --platforms "a b"     org-setup: platforms to enable the kanban toolset on
#                         for managing profiles (default: cli). Add each
#                         gateway platform people use to prompt them, such as
#                         "cli telegram".
#   --human-channel "PLATFORM CHAT_ID [THREAD_ID|-] [dm|group|channel|thread]"
#                         org-setup: a chat that gets the CEO's escalations and
#                         results (through the org-human-channels plugin).
#                         Repeat for more channels. Replaces the CEO's list.
#   --memory-bank BANK    org-setup: give every profile shared Hindsight memory
#                         in this bank (the company bank): the hindsight memory
#                         provider recalls from it, and the org-memory plugin
#                         stores one memory per finished card. Needs
#                         --memory-url; the API key must be in Hermes'
#                         environment as HINDSIGHT_API_KEY.
#   --memory-url URL      org-setup: the Hindsight API URL for --memory-bank.
#   --dry-run             Print what would happen and change nothing.
#   -h, --help            Show this help.
#
# Environment: HERMES_BIN names the Hermes command (default: hermes).

set -u

HERMES=${HERMES_BIN:-hermes}
SRC=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
MODEL_KEYS="provider default base_url api_mode"

command=install
only=""
model_from=default
provider=""
model=""
base_url=""
no_model=0
with_credentials=0
dry_run=0
org_setup=1
workdir=""
platforms=cli
channels=""
ORG_ENTRY=ceo
memory_bank=""
memory_url=""
PLUGIN=org-human-channels
CHECK_PLUGIN=org-handoff-check
MEMORY_PLUGIN=org-memory
NL='
'

usage() { sed -n '2,/^$/p' "$0" | sed -e 's/^# \{0,1\}//'; }
die() { echo "error: $*" >&2; exit 2; }
need_value() { [ "$#" -ge 2 ] || die "$1 needs a value"; }

while [ "$#" -gt 0 ]; do
  case "$1" in
    install|update|org-setup|check|list) command=$1 ;;
    --no-org-setup) org_setup=0 ;;
    --workdir) need_value "$@"; workdir=$2; shift ;;
    --platforms) need_value "$@"; platforms=$2; shift ;;
    --human-channel) need_value "$@"; channels="$channels$2$NL"; shift ;;
    --memory-bank) need_value "$@"; memory_bank=$2; shift ;;
    --memory-url) need_value "$@"; memory_url=$2; shift ;;
    --only) need_value "$@"; only=$2; shift ;;
    --model-from) need_value "$@"; model_from=$2; shift ;;
    --provider) need_value "$@"; provider=$2; shift ;;
    --model) need_value "$@"; model=$2; shift ;;
    --base-url) need_value "$@"; base_url=$2; shift ;;
    --no-model) no_model=1 ;;
    --with-credentials) with_credentials=1 ;;
    --dry-run) dry_run=1 ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown argument: $1 (see --help)" ;;
  esac
  shift
done

if [ -n "$provider" ] && [ -z "$model" ]; then die "--provider needs --model"; fi
if [ -n "$model" ] && [ -z "$provider" ]; then die "--model needs --provider"; fi
if [ -n "$base_url" ] && [ -z "$provider" ]; then die "--base-url needs --provider and --model"; fi
if [ "$with_credentials" -eq 1 ] && [ "$no_model" -eq 1 ]; then die "--with-credentials copies the model too; do not combine it with --no-model"; fi
case "$workdir" in ''|/*) ;; *) die "--workdir must be an absolute path" ;; esac
printf '%s' "$channels" | while read -r platform chat _rest; do
  [ -n "$chat" ] || die "--human-channel needs a platform and a chat id, for example \"telegram 12345678\""
done || exit 2
if [ -n "$memory_bank" ] || [ -n "$memory_url" ]; then
  [ -n "$memory_bank" ] && [ -n "$memory_url" ] || die "--memory-bank and --memory-url go together"
  case "$memory_bank" in *[!A-Za-z0-9._:-]*) die "--memory-bank may contain only letters, digits and . _ : -" ;; esac
  case "$memory_url" in http://*|https://*) ;; *) die "--memory-url must start with http:// or https://" ;; esac
  case "$memory_url" in *[\"\\\ ]*) die "--memory-url must not contain quotes, backslashes or spaces" ;; esac
fi

command -v "$HERMES" >/dev/null 2>&1 || die "'$HERMES' not found; run this where Hermes is installed"
[ -d "$SRC/profiles" ] || die "no profiles directory in $SRC"

# Print the directory Hermes keeps a profile in; fail when the profile does not exist.
# Hermes decides where profiles live, so ask it instead of assuming a path.
profile_dir() {
  config_path=$("$HERMES" -p "$1" config path </dev/null 2>/dev/null) || return 1
  config_path=$(printf '%s\n' "$config_path" | tail -n 1)
  case "$config_path" in
    /*/config.yaml) dirname -- "$config_path" ;;
    *) return 1 ;;
  esac
}

profile_dir default >/dev/null || die "'$HERMES -p default config path' failed; is Hermes set up for this user?"

# A profile whose profile.yaml has `install: manual` (top level) is set up by hand (its README
# says how), because the defaults this script applies would weaken it: it would be created with
# every toolset, and org-setup would give it shared memory and the pyramid handoff check. This
# script never creates, updates or configures it; list, install, update, org-setup and check
# print a "manual: not managed" line for it, and check compares its installed SOUL.md with the
# repo's outside the "Voice rules" section (read only).
#
# install_mode NAME prints "default" (no install key), "manual", or "invalid: <why>". It reads
# the key the way YAML does for the forms people write: quotes, spaces, a trailing comment and
# CRLF line endings. Any other value, a second install line, a key that looks like a misspelling
# of `install` (Install, instal, installation, ...) or a missing profile.yaml is invalid, and the
# script refuses to run (it fails closed) rather than install the profile with every default.
# scripts/validate_profiles.py applies the same rule in CI.
install_mode() {
  [ -f "$SRC/profiles/$1/profile.yaml" ] || { echo "invalid: no profile.yaml"; return 0; }
  awk -v sq="'" '
    function unquote(s,   c) {
      c = substr(s, 1, 1)
      if (length(s) >= 2 && (c == "\"" || c == sq) && substr(s, length(s), 1) == c) return substr(s, 2, length(s) - 2)
      return s
    }
    { sub(/\r$/, "") }
    /^[^ \t#-]/ {
      line = $0
      key = line
      sub(/[ \t]*:.*$/, "", key)
      key = unquote(key)
      if (tolower(key) !~ /^inst[a-z0-9_]*$/) next
      count++
      if (key != "install" || index(line, ":") == 0) { bad = line; next }
      value = substr(line, index(line, ":") + 1)
      sub(/[ \t]+#.*$/, "", value)
      gsub(/^[ \t]+|[ \t]+$/, "", value)
      if (unquote(value) == "manual") manual = 1; else bad = line
    }
    END {
      if (count > 1) print "invalid: more than one install line"
      else if (bad != "") print "invalid: " bad
      else if (manual) print "manual"
      else print "default"
    }' "$SRC/profiles/$1/profile.yaml"
}

is_manual() { [ "$(install_mode "$1")" = manual ]; }

for dir in "$SRC"/profiles/*/; do
  name=$(basename "$dir")
  mode=$(install_mode "$name")
  case "$mode" in
    default|manual) ;;
    *) die "profiles/$name/profile.yaml: install must be 'manual' or left out (${mode#invalid: }); nothing was changed" ;;
  esac
done

for name in $only; do
  [ -d "$SRC/profiles/$name" ] || die "no such profile in this repo: $name"
  if is_manual "$name"; then
    case "$command" in
      list|check) ;;
      *) die "$name is installed by hand (install: manual); see profiles/$name/README.md" ;;
    esac
  fi
done

selected() {
  for dir in "$SRC"/profiles/*/; do
    name=$(basename "$dir")
    if [ -n "$only" ]; then
      case " $only " in *" $name "*) ;; *) continue ;; esac
    fi
    is_manual "$name" && continue
    echo "$name"
  done
}

# The install: manual profiles in the selection.
manual_selected() {
  for dir in "$SRC"/profiles/*/; do
    name=$(basename "$dir")
    if [ -n "$only" ]; then
      case " $only " in *" $name "*) ;; *) continue ;; esac
    fi
    is_manual "$name" && echo "$name"
  done
}

print_manual() {  # what the owner does by hand
  for name in $(manual_selected); do
    echo "manual: not managed  $name ($1 by hand: profiles/$name/README.md)"
  done
}

# The generated org-position region of a SOUL.md, markers included; empty when there is none.
org_region() {
  sed -n '/^<!-- BEGIN GENERATED: org-position -->$/,/^<!-- END GENERATED: org-position -->$/p' "$1" 2>/dev/null
}

# A SOUL.md without the body of its "Voice rules" section: the heading line stays, the lines
# under it are dropped up to the next heading of level 1 to 3 or the generated org-position
# region. The owner writes the principal's voice rules there in the installed copy only, so
# check compares everything else.
outside_voice_rules() {
  awk '
    { line = $0; sub(/\r$/, "", line) }
    skip && (line ~ /^##?#?[ \t]/ || line ~ /^<!-- BEGIN GENERATED: org-position -->$/) { skip = 0 }
    skip { next }
    { print }
    line ~ /^##?#?[ \t]+Voice rules[ \t]*$/ { skip = 1 }
  ' "$1" 2>/dev/null
}

# Model settings to give each new profile, one "key value" pair per line.
model_settings=""
load_model_settings() {
  [ "$no_model" -eq 1 ] && return 0
  # With --with-credentials Hermes copies the default profile's model itself.
  if [ "$with_credentials" -eq 1 ] && [ -z "$provider" ] && [ "$model_from" = default ]; then return 0; fi
  if [ -n "$provider" ]; then
    model_settings="provider $provider
default $model"
    if [ -n "$base_url" ]; then
      model_settings="$model_settings
base_url $base_url"
    fi
    return 0
  fi
  for key in $MODEL_KEYS; do
    value=$("$HERMES" -p "$model_from" config get "model.$key" </dev/null 2>/dev/null) || continue
    [ -n "$value" ] || continue
    model_settings="$model_settings
$key $value"
  done
  model_settings=$(printf '%s\n' "$model_settings" | sed '/^$/d')
  if [ -z "$model_settings" ]; then
    die "profile '$model_from' has no model settings to copy; pass --provider and --model, or --no-model"
  fi
}

apply_model_settings() {
  [ -n "$model_settings" ] || return 0
  printf '%s\n' "$model_settings" | while read -r key value; do
    "$HERMES" -p "$1" config set "model.$key" "$value" </dev/null >/dev/null 2>&1 \
      || echo "  could not set model.$key on $1"
  done
}

check_create_flags() {
  help=$("$HERMES" profile create --help </dev/null 2>&1)
  flags="--no-skills --no-alias"
  [ "$with_credentials" -eq 1 ] || flags="--no-credentials $flags"
  for flag in $flags; do
    case "$help" in
      *"$flag"*) ;;
      *) die "this Hermes version has no 'profile create $flag'; update Hermes first" ;;
    esac
  done
}

copy_skills() {
  # Replace each skill that comes from this repo; leave the profile's other skills alone.
  for skill in "$1"/skills/*/; do
    [ -d "$skill" ] || continue
    entry=$(basename "$skill")
    rm -rf "$2/skills/$entry"
    cp -R "$skill" "$2/skills/$entry"
  done
}

do_list() {
  for name in $(selected); do
    if dest=$(profile_dir "$name"); then echo "installed      $name  $dest"; else echo "not installed  $name"; fi
  done
  for name in $(manual_selected); do
    if dest=$(profile_dir "$name"); then where="installed  $dest"; else where="not installed"; fi
    echo "manual: not managed  $name  $where (set up by hand: profiles/$name/README.md)"
  done
}

do_install() {
  check_create_flags
  load_model_settings
  credentials_flag=--no-credentials
  if [ "$with_credentials" -eq 1 ]; then
    credentials_flag=""
    echo "credentials: Hermes copies the default profile's API keys into each new profile"
  fi
  if [ -n "$model_settings" ]; then
    echo "model settings for new profiles:"
    printf '%s\n' "$model_settings" | sed 's/^/  /'
  elif [ "$with_credentials" -eq 1 ] && [ "$no_model" -eq 0 ]; then
    echo "model settings for new profiles: copied by Hermes from the default profile"
  else
    echo "model settings for new profiles: none"
  fi
  installed=0; skipped=0; failed=0
  for name in $(selected); do
    dir="$SRC/profiles/$name"
    if profile_dir "$name" >/dev/null; then
      echo "skipped (already exists): $name"; skipped=$((skipped + 1)); continue
    fi
    if [ "$dry_run" -eq 1 ]; then
      echo "would install: $name"; installed=$((installed + 1)); continue
    fi
    # shellcheck disable=SC2086  # credentials_flag is empty or one word
    if ! output=$("$HERMES" profile create "$name" $credentials_flag --no-skills --no-alias </dev/null 2>&1); then
      echo "FAILED to create: $name"
      printf '%s\n' "$output" | sed 's/^/  /'
      failed=$((failed + 1)); continue
    fi
    if ! dest=$(profile_dir "$name") || [ ! -d "$dest" ]; then
      echo "FAILED: Hermes created $name, but its directory was not found"
      failed=$((failed + 1)); continue
    fi
    mkdir -p "$dest/skills"
    if cp "$dir/SOUL.md" "$dest/SOUL.md" && cp "$dir/profile.yaml" "$dest/profile.yaml" && copy_skills "$dir" "$dest"; then
      apply_model_settings "$name"
      echo "installed: $name"; installed=$((installed + 1))
    else
      echo "FAILED to copy files: $name"; failed=$((failed + 1))
    fi
  done
  echo "install finished: $installed installed, $skipped skipped, $failed failed"
  print_manual "install it"
  [ "$failed" -eq 0 ]
}

do_update() {
  updated=0; missing=0
  for name in $(selected); do
    dir="$SRC/profiles/$name"
    if ! dest=$(profile_dir "$name"); then
      echo "not installed: $name"; missing=$((missing + 1)); continue
    fi
    if [ "$dry_run" -eq 1 ]; then
      echo "would update: $name"; updated=$((updated + 1)); continue
    fi
    mkdir -p "$dest/skills"
    cp "$dir/SOUL.md" "$dest/SOUL.md"
    copy_skills "$dir" "$dest"
    echo "updated: $name"; updated=$((updated + 1))
  done
  echo "update finished: $updated updated, $missing not installed"
  print_manual "update its SOUL.md"
}

# Read-only check of a hand-installed profile: is its installed SOUL.md the repo's, apart from
# the body of the "Voice rules" section (outside_voice_rules)? Prints each problem; returns 1 if
# there is any. The Org Position region is compared too, as part of everything else.
check_manual() {  # name
  echo "manual: not managed  $1 (installed by hand; checking its SOUL.md outside the Voice rules section)"
  if ! dest=$(profile_dir "$1"); then
    echo "  not installed: $1 (not counted as a problem)"; return 0
  fi
  repo_soul="$SRC/profiles/$1/SOUL.md"
  if [ ! -f "$repo_soul" ]; then
    echo "  no SOUL.md in this repo to compare for $1 (its drafts are not installed yet)"; return 1
  fi
  if [ -z "$(org_region "$repo_soul")" ]; then
    echo "  the repo's SOUL.md for $1 has no generated org-position region (run scripts/sync_org.py)"; return 1
  fi
  if [ ! -f "$dest/SOUL.md" ] || [ "$(outside_voice_rules "$repo_soul")" != "$(outside_voice_rules "$dest/SOUL.md")" ]; then
    echo "  SOUL.md differs from the repo outside the Voice rules section, or is missing: $1 (copy it again and add the voice rules: profiles/$1/README.md)"
    return 1
  fi
  echo "  SOUL.md matches the repo outside the Voice rules section: $1"
}

do_check() {
  problems=0; checked=0
  for name in $(selected); do
    dir="$SRC/profiles/$name"
    if ! dest=$(profile_dir "$name"); then
      echo "not installed: $name"; problems=$((problems + 1)); continue
    fi
    checked=$((checked + 1))
    if ! cmp -s "$dir/SOUL.md" "$dest/SOUL.md"; then
      echo "SOUL.md differs or is missing: $name"; problems=$((problems + 1))
    fi
    for skill in "$dir"/skills/*/; do
      [ -d "$skill" ] || continue
      entry=$(basename "$skill")
      if ! diff -rq "$skill" "$dest/skills/$entry" >/dev/null 2>&1; then
        echo "skill differs or is missing: $name/$entry"; problems=$((problems + 1))
      fi
    done
    if ! "$HERMES" -p "$name" config get model.default </dev/null >/dev/null 2>&1; then
      echo "no model set: $name"; problems=$((problems + 1))
    fi
  done
  for name in $(manual_selected); do
    check_manual "$name" || problems=$((problems + 1))
  done
  echo "check finished: $checked profiles checked, $problems problems"
  [ "$problems" -eq 0 ]
}

# ---------------------------------------------------------------- org workflow

# Profiles that assign cards to other profiles; generated by scripts/sync_org.py.
managers() { sed -e '/^#/d' -e '/^$/d' "$SRC/scripts/org-managers.txt"; }

is_selected() {
  [ -z "$only" ] && return 0
  case " $only " in *" $1 "*) return 0 ;; *) return 1 ;; esac
}

org_workdir() {
  if [ -n "$workdir" ]; then echo "$workdir"; else echo "$(profile_dir default)/org-work"; fi
}

# Run a command, or only print it with --dry-run.
run() {
  if [ "$dry_run" -eq 1 ]; then echo "  would run: $*"; return 0; fi
  "$@" </dev/null >/dev/null 2>&1
}

kanban_enabled() {  # profile platform
  "$HERMES" -p "$1" tools list --platform "$2" </dev/null 2>/dev/null | grep -qE "enabled +kanban( |$)"
}

# Copy a plugin from this repo into a profile's plugins directory and enable it there.
install_plugin() {  # plugin profile
  plugin_dest="$(profile_dir "$2")/plugins/$1"
  if [ "$dry_run" -eq 1 ]; then echo "  would install the $1 plugin to $plugin_dest and enable it"; return 0; fi
  mkdir -p "$plugin_dest" && cp "$SRC/plugins/$1/plugin.yaml" "$SRC/plugins/$1/__init__.py" "$plugin_dest/" \
    && "$HERMES" -p "$2" plugins enable "$1" </dev/null >/dev/null 2>&1
}

# Give a profile shared Hindsight memory: the hindsight provider (recall from the company bank;
# no per-turn storage, but a profile may save its own memories on purpose, also on Kanban cards,
# tagged profile:<name>) and the org-memory plugin (one memory per finished card; client cards go
# to their client bank).
setup_memory() {  # profile
  dest=$(profile_dir "$1") || return 1
  if [ "$dry_run" -eq 1 ]; then echo "  would give $1 the hindsight memory provider on bank $memory_bank"; return 0; fi
  if [ ! -f "$dest/plugins/hindsight/plugin.yaml" ]; then
    "$HERMES" -p "$1" plugins install hindsight --yes-deps --enable </dev/null >/dev/null 2>&1 || return 1
  fi
  mkdir -p "$dest/hindsight" || return 1
  cat > "$dest/hindsight/config.json" <<EOF || return 1
{
  "mode": "local_external",
  "api_url": "$memory_url",
  "bank_id": "$memory_bank",
  "auto_recall": true,
  "recall_types": "observation,world,experience",
  "auto_retain": false,
  "memory_mode": "hybrid",
  "retain_kanban": true,
  "retain_tags": ["profile:$1"],
  "retain_source": "hermes-profile:$1",
  "retain_indicator": false
}
EOF
  "$HERMES" -p "$1" config set memory.provider hindsight </dev/null >/dev/null 2>&1 || return 1
  set_memory_key "$dest/.env" || return 1
  install_plugin "$MEMORY_PLUGIN" "$1"
}

# Kanban workers see only their own profile's secrets, not the gateway's environment, so the
# Hindsight key goes into each profile's .env. The value is read from this script's environment
# (never from a command line) and the file stays private.
set_memory_key() {  # env file
  if [ -z "${HINDSIGHT_API_KEY:-}" ]; then
    grep -q '^HINDSIGHT_API_KEY=.' "$1" 2>/dev/null && return 0
    echo "  no HINDSIGHT_API_KEY in this environment or in $1" >&2; return 1
  fi
  tmp="$1.org-setup.$$"
  if (umask 077 && awk 'BEGIN { v = ENVIRON["HINDSIGHT_API_KEY"] }
      /^HINDSIGHT_API_KEY=/ { if (!done) print "HINDSIGHT_API_KEY=" v; done = 1; next }
      { print }
      END { if (!done) print "HINDSIGHT_API_KEY=" v }' "$1" 2>/dev/null > "$tmp") && mv "$tmp" "$1"; then
    return 0
  fi
  rm -f "$tmp"; return 1
}

# Print each problem with a profile's copy of a plugin; return 1 if there is any.
plugin_problems() {  # plugin profile
  plugin_dest="$(profile_dir "$2")/plugins/$1"
  ok=0
  for f in plugin.yaml __init__.py; do
    cmp -s "$SRC/plugins/$1/$f" "$plugin_dest/$f" || { echo "org: plugin $1 is missing or differs in $2: $f"; ok=1; }
  done
  "$HERMES" -p "$2" config get plugins.enabled </dev/null 2>/dev/null | grep -q "$1" \
    || { echo "org: plugin $1 is not enabled in $2"; ok=1; }
  return "$ok"
}

do_org_setup() {
  [ -f "$SRC/scripts/org-managers.txt" ] || die "scripts/org-managers.txt is missing; run scripts/sync_org.py"
  work=$(org_workdir)
  errors=0
  echo "org setup (work directory: $work)"

  # 1. Board and shared work directory: Kanban deletes a card's scratch workspace when the
  #    card completes, so output that other profiles read must live in a kept directory.
  if [ "$dry_run" -eq 1 ]; then echo "  would create $work"; else mkdir -p "$work" || { echo "  FAILED to create $work"; errors=$((errors + 1)); }; fi
  run "$HERMES" kanban init || { echo "  FAILED: hermes kanban init"; errors=$((errors + 1)); }
  run "$HERMES" kanban boards set-default-workdir default "$work" \
    || { echo "  FAILED to set the default board's work directory"; errors=$((errors + 1)); }

  # 2. Instance settings: the org chart routes work, not Hermes' auto-decomposer, and
  #    unassigned work goes to the CEO.
  for setting in "kanban.auto_decompose false" "kanban.default_assignee $ORG_ENTRY" "kanban.orchestrator_profile $ORG_ENTRY"; do
    # shellcheck disable=SC2086  # "key value", split on purpose
    run "$HERMES" config set $setting || { echo "  FAILED: hermes config set $setting"; errors=$((errors + 1)); }
  done
  echo "  instance: decomposer off; unassigned cards go to $ORG_ENTRY"

  # 3. Managers can create cards from a chat; card workers get the tools automatically.
  for name in $(managers); do
    is_selected "$name" || continue
    if ! profile_dir "$name" >/dev/null; then echo "  not installed, skipped: $name"; continue; fi
    for platform in $platforms; do
      run "$HERMES" -p "$name" tools enable --platform "$platform" kanban \
        || { echo "  FAILED to enable kanban for $name on $platform"; errors=$((errors + 1)); }
    done
  done
  echo "  kanban toolset enabled for managing profiles on: $platforms"

  # 4. Every installed profile learns where the work directory is, and gets the plugin that
  #    refuses a kanban_complete whose handoff the next profile could not use. Workers load
  #    plugins from their own profile, so it goes into each one.
  checked=0
  for name in $(selected); do
    dest=$(profile_dir "$name") || continue
    if [ "$dry_run" -eq 0 ]; then
      printf '%s\n' "$work" > "$dest/org-workdir" || { echo "  FAILED to write $dest/org-workdir"; errors=$((errors + 1)); }
    fi
    if install_plugin "$CHECK_PLUGIN" "$name" >/dev/null; then checked=$((checked + 1)); else
      echo "  FAILED to install or enable the $CHECK_PLUGIN plugin in $name"; errors=$((errors + 1)); fi
  done
  echo "  plugin $CHECK_PLUGIN in $checked profile(s): handoffs are checked before a card completes"

  # 4b. Shared company memory (only with --memory-bank). The Hindsight provider never stores
  #     Kanban worker turns, so org-memory stores each finished card instead.
  if [ -n "$memory_bank" ]; then
    [ -n "${HINDSIGHT_API_KEY:-}" ] || echo "  note: HINDSIGHT_API_KEY is not set here; profiles that do not already have it in their .env will fail"
    remembered=0
    for name in $(selected); do
      profile_dir "$name" >/dev/null || continue
      if setup_memory "$name" >/dev/null; then remembered=$((remembered + 1)); else
        echo "  FAILED to set up shared memory for $name"; errors=$((errors + 1)); fi
    done
    echo "  shared memory in $remembered profile(s): bank $memory_bank at $memory_url (recall; one memory per finished card)"
  fi

  # 5. The plugin that subscribes a profile's human channels to the cards it claims. A Kanban
  #    worker cannot subscribe chats itself, so this runs in the dispatcher (the default profile's gateway).
  if install_plugin "$PLUGIN" default; then
    [ "$dry_run" -eq 1 ] || echo "  plugin $PLUGIN installed and enabled (restart the gateway to load a new version)"
  else
    echo "  FAILED to install or enable the $PLUGIN plugin"; errors=$((errors + 1))
  fi

  # 6. Human channels for the CEO's escalations.
  if is_selected "$ORG_ENTRY" && ceo_dir=$(profile_dir "$ORG_ENTRY"); then
    if [ -n "$channels" ]; then
      if [ "$dry_run" -eq 1 ]; then
        echo "  would write $(printf '%s' "$channels" | grep -c .) human channel(s) to $ceo_dir/human-channels.txt"
      else
        if { echo "# Written by scripts/install_profiles.sh --human-channel. One per line:"
             echo "# <platform> <chat id> [<thread id>|-] [dm|group|channel|thread]"
             printf '%s' "$channels"; } > "$ceo_dir/human-channels.txt"; then
          echo "  human channels for $ORG_ENTRY: $(printf '%s' "$channels" | grep -c .)"
        else
          echo "  FAILED to write $ceo_dir/human-channels.txt"; errors=$((errors + 1))
        fi
      fi
    elif [ -f "$ceo_dir/human-channels.txt" ]; then
      echo "  human channels for $ORG_ENTRY: kept $ceo_dir/human-channels.txt"
    else
      echo "  no human channels: $ORG_ENTRY's escalations show only on the board and dashboard."
      echo "    Add one with: $0 org-setup --only $ORG_ENTRY --human-channel \"<platform> <chat id>\""
    fi
  fi

  echo "  the gateway runs the Kanban dispatcher: cards are only worked while it runs (hermes gateway status)"
  [ "$command" = org-setup ] && print_manual "set it up"
  echo "org setup finished: $errors errors"
  [ "$errors" -eq 0 ]
}

check_org() {
  problems=0
  value=$("$HERMES" config get kanban.auto_decompose </dev/null 2>/dev/null)
  [ "$value" = false ] || { echo "org: kanban.auto_decompose is '$value', not false"; problems=$((problems + 1)); }
  value=$("$HERMES" config get kanban.default_assignee </dev/null 2>/dev/null)
  [ "$value" = "$ORG_ENTRY" ] || { echo "org: kanban.default_assignee is '$value', not $ORG_ENTRY"; problems=$((problems + 1)); }
  for name in $(managers); do
    is_selected "$name" || continue
    profile_dir "$name" >/dev/null || continue
    for platform in $platforms; do
      kanban_enabled "$name" "$platform" || { echo "org: kanban toolset not enabled: $name ($platform)"; problems=$((problems + 1)); }
    done
  done
  first_work=""
  for name in $(selected); do
    dest=$(profile_dir "$name") || continue
    if [ ! -f "$dest/org-workdir" ]; then
      echo "org: no org-workdir file: $name"; problems=$((problems + 1))
    else
      this_work=$(cat "$dest/org-workdir")
      if [ ! -d "$this_work" ]; then
        echo "org: work directory missing: $this_work ($name)"; problems=$((problems + 1))
      elif [ ! -w "$this_work" ]; then
        echo "org: work directory not writable: $this_work ($name)"; problems=$((problems + 1))
      fi
      # Every profile must use the same directory, or handoff paths point where other profiles do not look.
      # A profile with a different value was usually edited by hand or by an agent: run org-setup again.
      if [ -z "$first_work" ]; then first_work=$this_work
      elif [ "$this_work" != "$first_work" ]; then
        echo "org: $name uses work directory $this_work, others use $first_work (run org-setup again)"; problems=$((problems + 1))
      fi
    fi
    plugin_problems "$CHECK_PLUGIN" "$name" || problems=$((problems + 1))
    # Shared memory: checked when --memory-bank is given or the profile has a provider config.
    if [ -n "$memory_bank" ] || [ -f "$dest/hindsight/config.json" ]; then
      if [ -n "$memory_bank" ] && ! grep -q "\"bank_id\": \"$memory_bank\"" "$dest/hindsight/config.json" 2>/dev/null; then
        echo "org: $name does not use memory bank $memory_bank"; problems=$((problems + 1))
      fi
      grep -q '"retain_kanban": true' "$dest/hindsight/config.json" 2>/dev/null \
        || { echo "org: $name cannot save its own memories on Kanban cards (retain_kanban; run org-setup again)"; problems=$((problems + 1)); }
      [ "$("$HERMES" -p "$name" config get memory.provider </dev/null 2>/dev/null)" = hindsight ] \
        || { echo "org: memory.provider is not hindsight in $name"; problems=$((problems + 1)); }
      plugin_problems "$MEMORY_PLUGIN" "$name" || problems=$((problems + 1))
      grep -q '^HINDSIGHT_API_KEY=.' "$dest/.env" 2>/dev/null \
        || { echo "org: no HINDSIGHT_API_KEY in $name's .env (Kanban workers cannot reach Hindsight)"; problems=$((problems + 1)); }
    fi
  done
  plugin_problems "$PLUGIN" default || problems=$((problems + 1))
  if is_selected "$ORG_ENTRY" && ceo_dir=$(profile_dir "$ORG_ENTRY") && [ ! -f "$ceo_dir/human-channels.txt" ]; then
    echo "org: note: $ORG_ENTRY has no human channels (not counted as a problem)"
  fi
  [ "$problems" -eq 0 ]
}

echo "default profile: $(profile_dir default)"
case "$command" in
  install)
    do_install; status=$?
    if [ "$org_setup" -eq 1 ]; then do_org_setup || status=1; fi
    exit "$status" ;;
  update) do_update ;;
  org-setup) do_org_setup ;;
  check) do_check; status=$?; check_org || status=1; exit "$status" ;;
  list) do_list ;;
esac
