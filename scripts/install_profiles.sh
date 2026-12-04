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
#   install   Create each profile that does not exist yet (default).
#   update    Refresh SOUL.md and the repo's skills in profiles already installed.
#   check     Compare installed profiles with this repo; exit 1 on a difference.
#   list      Print each profile name and whether it is installed.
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

usage() { sed -n '2,/^$/p' "$0" | sed -e 's/^# \{0,1\}//'; }
die() { echo "error: $*" >&2; exit 2; }
need_value() { [ "$#" -ge 2 ] || die "$1 needs a value"; }

while [ "$#" -gt 0 ]; do
  case "$1" in
    install|update|check|list) command=$1 ;;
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

for name in $only; do
  [ -d "$SRC/profiles/$name" ] || die "no such profile in this repo: $name"
done

selected() {
  for dir in "$SRC"/profiles/*/; do
    name=$(basename "$dir")
    if [ -n "$only" ]; then
      case " $only " in *" $name "*) ;; *) continue ;; esac
    fi
    echo "$name"
  done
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
  echo "check finished: $checked profiles checked, $problems problems"
  [ "$problems" -eq 0 ]
}

echo "default profile: $(profile_dir default)"
case "$command" in
  install) do_install ;;
  update) do_update ;;
  check) do_check ;;
  list) do_list ;;
esac
