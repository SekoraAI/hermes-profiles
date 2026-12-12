#!/bin/sh
# Test the repo_access output of scripts/install_profiles.sh against a stub Hermes.
#
# Usage: sh scripts/test_install_profiles.sh
#        SH=dash sh scripts/test_install_profiles.sh   (run the installer with another shell)
#
# It copies the installer into a temporary repo with four profiles (write access, no write
# access, no repo_access key, a block in the wrong format), runs `install --dry-run` and
# `install` with HERMES_BIN pointing at a stub, and compares the output with the expected
# text. It also checks that repo_access never changes the exit code. Needs only a POSIX
# shell; nothing outside the temporary directory is read or written.

set -u

SH=${SH:-sh}
HERE=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
TMP=$(mktemp -d "${TMPDIR:-/tmp}/install-profiles-test.XXXXXX") || exit 1
trap 'rm -rf "$TMP"' EXIT INT TERM
failures=0

REPO=$TMP/repo
STATE=$TMP/state
mkdir -p "$REPO/scripts" "$STATE/default"
cp "$HERE/install_profiles.sh" "$REPO/scripts/install_profiles.sh"

# A stub `hermes`: profiles are directories under $STUB_STATE; the default profile exists.
cat > "$TMP/hermes" <<'EOF'
#!/bin/sh
p=default
if [ "$1" = -p ]; then p=$2; shift 2; fi
case "$1 ${2:-}" in
  "config path") [ -d "$STUB_STATE/$p" ] || exit 1; echo "$STUB_STATE/$p/config.yaml" ;;
  "config get") case "${3:-}" in model.provider) echo stub-provider ;; model.default) echo stub-model ;; *) exit 1 ;; esac ;;
  "profile create")
    if [ "${3:-}" = --help ]; then echo "--no-credentials --no-skills --no-alias"; else mkdir -p "$STUB_STATE/$3"; fi ;;
  *) exit 0 ;;
esac
EOF
chmod +x "$TMP/hermes"

profile() {  # name, then the profile.yaml tail
  mkdir -p "$REPO/profiles/$1"
  printf '# %s\n' "$1" > "$REPO/profiles/$1/SOUL.md"
  printf 'description: "%s"\nskills:\n  required: []\n%s' "$1" "$2" > "$REPO/profiles/$1/profile.yaml"
}
profile alpha 'repo_access:
  write: [profiles, plugins]
  read: [website, application]
  review_only: false
'
profile beta 'repo_access:
  write: []
  read: [profiles, plugins, website, workflows, infrastructure, application]
  review_only: true
'
profile gamma 'org:
  division: "Test"
'
profile delta 'repo_access:
  write:
    - profiles
  read: []
  review_only: false
'

REMINDER="  Repo access: this profile is declared to need write access to profiles, plugins. Before it gets repo cards, the instance provisions one identity for this profile for each declared write class (project-level, never shared with another profile, never for client repositories) and verifies it, or records that none is needed."

expected() {  # would install|installed
  cat <<EOF
$1: alpha
  repo_access: write [profiles, plugins], read [website, application], review_only false
$REMINDER
$1: beta
  repo_access: write [], read [profiles, plugins, website, workflows, infrastructure, application], review_only true
  repo_access: no write access declared
$1: delta
  repo_access: not in the expected format; see repo_access in its profile.yaml
$1: gamma
  repo_access: not declared
install finished: 4 installed, 0 skipped, 0 failed
EOF
}

run_case() {  # label, expected-verb, installer args...
  label=$1; verb=$2; shift 2
  out=$(HERMES_BIN="$TMP/hermes" STUB_STATE="$STATE" "$SH" "$REPO/scripts/install_profiles.sh" "$@" 2>&1)
  status=$?
  # Keep only the per-profile lines and the summary (drop the header and model settings).
  got=$(printf '%s\n' "$out" | awk '/^(would install|installed): /{ f = 1 } /^install finished/{ print; exit } f')
  want=$(expected "$verb")
  if [ "$status" -ne 0 ]; then
    echo "FAIL $label: exit $status, want 0"; printf '%s\n' "$out" | sed 's/^/    /'; failures=$((failures + 1))
  elif [ "$got" != "$want" ]; then
    echo "FAIL $label: output differs"
    printf '%s\n' "$want" > "$TMP/want"; printf '%s\n' "$got" > "$TMP/got"
    diff "$TMP/want" "$TMP/got" | sed 's/^/    /'; failures=$((failures + 1))
  else
    echo "ok   $label"
  fi
}

run_case "install --dry-run prints repo_access" "would install" install --dry-run --no-org-setup
for d in "$STATE"/*; do
  [ "$(basename "$d")" = default ] || { echo "FAIL dry-run created a profile: $(basename "$d")"; failures=$((failures + 1)); }
done
run_case "install prints repo_access" "installed" install --no-org-setup

# A second install skips the existing profiles and prints no repo_access.
out=$(HERMES_BIN="$TMP/hermes" STUB_STATE="$STATE" "$SH" "$REPO/scripts/install_profiles.sh" install --no-org-setup 2>&1)
status=$?
if [ "$status" -ne 0 ] || printf '%s\n' "$out" | grep -q -e 'repo_access' -e 'Repo access'; then
  echo "FAIL install of existing profiles: exit $status or repo_access printed"; failures=$((failures + 1))
else
  echo "ok   install of existing profiles prints no repo_access"
fi

# update, check and list print no repo_access (check exits 1 here: the stub has no org setup).
for cmd in update check list; do
  out=$(HERMES_BIN="$TMP/hermes" STUB_STATE="$STATE" "$SH" "$REPO/scripts/install_profiles.sh" "$cmd" 2>&1)
  if printf '%s\n' "$out" | grep -q -e 'repo_access' -e 'Repo access'; then
    echo "FAIL $cmd prints repo_access"; failures=$((failures + 1))
  else
    echo "ok   $cmd prints no repo_access"
  fi
done

if [ "$failures" -eq 0 ]; then echo "all installer repo_access tests passed"; exit 0; fi
echo "$failures installer repo_access test(s) failed"
exit 1
