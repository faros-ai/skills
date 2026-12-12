#!/bin/sh
set -eu

usage() {
  echo 'Usage: install.sh --agent codex|claude-code|cursor|copilot|gemini|antigravity [--project DIR] [--from RELEASE_DIR] [--uninstall]'
}
agent= project= core_for= update_for= to= source_dir=${FAROS_YEAR_REVIEW_RELEASE_DIR:-} uninstall=0
while [ "$#" -gt 0 ]; do
  case "$1" in
    --agent|--project|--from|--core-for|--update-for|--to)
      # An empty value is a mistake, not a missing option: `--project "$UNSET" --uninstall` must not reach the user scope.
      [ "$#" -ge 2 ] && [ -n "$2" ] || { usage >&2; exit 2; }
      case "$1" in
        --update-for) update_for=$2;; --to) to=$2;;
        --agent) agent=$2;; --project) project=$2;; --from) source_dir=$2;; --core-for) core_for=$2;;
      esac
      shift 2;;
    --uninstall) uninstall=1; shift;;
    --help|-h) usage; exit 0;;
    *) usage >&2; exit 2;;
  esac
done
if [ -n "$update_for$to" ]; then
  [ -n "$update_for" ] && [ -n "$to" ] && [ -z "$agent$project$core_for" ] && [ "$uninstall" = 0 ] || { usage >&2; exit 2; }
  previous=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)
  set -- --update-for "$update_for" --previous "$previous"
elif [ -n "$core_for" ]; then
  [ -z "$agent$project" ] && [ "$uninstall" = 0 ] || { usage >&2; exit 2; }
  set -- --core-for "$core_for"
else
  case "$agent" in codex|claude-code|cursor|copilot|gemini|antigravity) ;; *) usage >&2; exit 2;; esac
  set -- --agent "$agent"
  if [ -n "$project" ]; then set -- "$@" --project "$project"; fi
  if [ "$uninstall" = 1 ]; then set -- "$@" --uninstall; fi
fi

case "$(uname -s)" in Darwin) os=macos;; Linux) os=linux;; *) echo 'Use setup.ps1 on Windows.' >&2; exit 1;; esac
case "$(uname -m)" in aarch64|arm64) arch=arm64;; x86_64|amd64) arch=x64;; *) echo 'Unsupported CPU.' >&2; exit 1;; esac
target="$os-$arch"
file="faros-year-in-review-$target.tar.gz"
version= expected=
# Release builder embeds the version and checksums here for the standalone installer.
if [ -n "$update_for" ]; then
  [ -z "$version" ] || { usage >&2; exit 2; }
  version=$to
fi
if [ -z "$version" ]; then
  version=$(tr -d '\r\n' < "$(dirname "$0")/../assets/core-release.txt")
fi
case "$version" in ''|.*|*[!A-Za-z0-9._-]*) echo 'Invalid Year in Review release.' >&2; exit 1;; esac
# Keep only archive bytes and a digest in the reusable cache. Every interpreter is freshly extracted.
fail() { echo "$1" >&2; exit 1; }
case "${HOME:-}" in /*) ;; *) fail 'Faros requires an absolute home directory.';; esac
uid=$(id -u)
check_dir() {
  p=$1
  while :; do
    if [ "$os" = macos ]; then
      meta=$(/usr/bin/stat -Lf '%u %OMp%OLp' "$p") || exit 1
      # Darwin ACLs can grant writes independently of the POSIX mode; standard deny-delete entries are harmless.
      acl=$(LC_ALL=C /bin/ls -lde "$p") || fail "Cannot read the ACL on the Faros cache path at $p."
      if printf '%s\n' "$acl" | awk '/^[[:space:]]*[0-9]+: .* allow / && /write|append|add_file|add_subdirectory|delete|chown/ {bad=1} END {exit !bad}'; then
        fail "An ACL permits changes to the Faros cache path at $p."
      fi
    else meta=$(stat -Lc '%u %a' "$p") || exit 1; fi
    set -- $meta
    [ "$1" = 0 ] || [ "$1" = "$uid" ] || fail "Unexpected owner on the Faros cache path at $p."
    perm=$((0$2))
    if [ $((perm & 022)) -ne 0 ]; then
      [ "$1" = 0 ] && [ $((perm & 01000)) -ne 0 ] || fail "Faros cache ancestor is writable by another account: $p"
    fi
    [ "$p" != / ] || break
    p=$(dirname -- "$p")
  done
}
check_dir "$HOME"
home=$(CDPATH= cd -- "$HOME" && pwd -P)
check_dir "$home"
cache_root="$home/.faros-year-review-cache"
trust_root="$home/.faros-year-review-authorizations"
private_directory() {
  [ ! -L "$1" ] || fail 'The Faros cache cannot be a link.'
  (umask 077 && mkdir -p -- "$1")
  check_dir "$1"
  if [ "$os" = macos ]; then
    user=$(id -un)
    acl=$(LC_ALL=C /bin/ls -lde "$1") || fail 'Cannot read the Faros cache ACL.'
    if printf '%s\n' "$acl" | awk -v me="user:$user" '/^[[:space:]]*[0-9]+: .* allow / && $2 != me && $2 != "user:root" {bad=1} END {exit !bad}'; then
      fail 'An ACL grants another account access to the Faros cache.'
    fi
  fi
  if [ "$os" = macos ]; then mode=$(/usr/bin/stat -f '%u:%Lp' "$1"); else mode=$(stat -c '%u:%a' "$1"); fi
  [ "$mode" = "$uid:700" ] || fail "The Faros cache must be owned by you with mode 0700: $1"
}
private_directory "$cache_root"
private_directory "$trust_root"
hash() { if command -v sha256sum >/dev/null 2>&1; then sha256sum; else shasum -a 256; fi; }
channel=skills
if [ -n "$source_dir" ]; then
  case "$source_dir" in /*) ;; *) source_dir="$(pwd -P)/$source_dir";; esac
  identity=$(printf %s "$source_dir" | hash)
  channel="local-${identity%% *}"
fi
pin="$trust_root/$version-$target-$channel.sha256"
base="https://github.com/faros-ai/skills/releases/download/$version"
unavailable() {
  # The downloader's own message is a status code. Say what it means for the person.
  echo "Could not download $1 for Year in Review $version from $base." >&2
  echo "Check your connection and whether this release is available. Nothing was installed." >&2
  exit 1
}
fetch() {
  if [ -n "$source_dir" ]; then
    cp "$source_dir/$1" "$2"
    return 0
  elif command -v curl >/dev/null 2>&1; then
    # -q comes first so a personal curlrc cannot switch certificate checks off for this download.
    curl -q --fail --silent --location --proto '=https' --proto-redir '=https' "$base/$1" -o "$2" && return 0
  elif command -v wget >/dev/null 2>&1; then
    # A minimal Linux can have wget and no curl. Only a wget that can be held to HTTPS is used: the small one built
    # into BusyBox cannot. Personal settings are left out and no history file is written where the options exist.
    wget_help=$(wget --help 2>&1 || true)
    case "$wget_help" in
      *--https-only*) ;;
      *) echo 'This wget cannot be limited to HTTPS. Install curl or GNU Wget and retry.' >&2; exit 1;;
    esac
    wget_safe=
    case "$wget_help" in *--no-config*|*[Ww]get2*) wget_safe="$wget_safe --no-config";; esac
    case "$wget_help" in *--no-hsts*|*[Ww]get2*) wget_safe="$wget_safe --no-hsts";; esac
    # shellcheck disable=SC2086
    wget $wget_safe --quiet --https-only --output-document="$2" "$base/$1" && return 0
  else
    : # GitHub CLI can also fetch a private release without curl or wget.
  fi
  if command -v gh >/dev/null 2>&1 && GH_PROMPT_DISABLED=1 gh release download "$version" --repo faros-ai/skills --pattern "$1" --output "$2" --clobber >/dev/null 2>&1; then
    return 0
  fi
  unavailable "$1"
}
umask 077
# A cache restore can only restore bytes. Authorizations come from the selected release or a prior verified setup.
check_pin() {
  if [ -e "$1" ] || [ -L "$1" ]; then
    [ -f "$1" ] && [ ! -L "$1" ] || fail "Invalid release pin: $1"
    if [ "$os" = macos ]; then file_meta=$(/usr/bin/stat -f '%u:%l:%Lp' "$1"); else file_meta=$(stat -c '%u:%h:%a' "$1"); fi
    [ "$file_meta" = "$uid:1:600" ] || fail "Faros requires a private release pin: $1"
    check_dir "$1"
  fi
}
check_pin "$pin"
tmp=$(mktemp -d "$cache_root/.run.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
# The managed binding constrains an independently authorized release. It never authorizes an interpreter.
bound=0
entry_digest=
if [ -n "$expected" ] && [ -z "$source_dir" ]; then bound=1; fi
if [ -n "$core_for" ]; then
  binding="$core_for/assets/core-archive.sha256"
  marker="$core_for/.faros-year-review.json"
  if [ -e "$marker" ] || [ -L "$marker" ]; then
    [ -f "$marker" ] && [ ! -L "$marker" ] || fail 'Invalid managed skill receipt.'
    [ -f "$binding" ] && [ ! -L "$binding" ] || fail 'Missing archive binding for the installed Year in Review skill.'
    entry_digest=$(cat "$binding") || fail 'Cannot read archive binding.'
    case "$entry_digest" in *[!0-9a-f]*|'') fail 'Invalid checksum in installed archive binding.';; esac
    [ "${#entry_digest}" = 64 ] || fail 'Invalid checksum in installed archive binding.'
    entry_path=$(CDPATH= cd -- "$core_for" && pwd -P)
    scope=$(printf %s "$entry_path" | hash)
    scope_pin="$trust_root/$version-$target-scope-${scope%% *}.sha256"
    check_pin "$scope_pin"
    if [ -f "$scope_pin" ]; then
      approved=$(cat "$scope_pin")
      [ "$approved" = "$entry_digest" ] || fail 'Managed archive binding differs from private installation authorization.'
      [ -z "$expected" ] || [ "$expected" = "$approved" ] || fail 'Conflicting archive authorization.'
      expected=$approved
    fi
    bound=1
  elif [ -e "$binding" ] || [ -L "$binding" ]; then
    fail 'Invalid checksum: unexpected archive binding in an unmanaged Year in Review skill.'
  fi
fi
# An unmounted drive can leave an empty directory at its former mount point.
live_source=0
if [ -n "$source_dir" ]; then
  for asset in SHA256SUMS "$file"; do
    if [ -e "$source_dir/$asset" ] || [ -L "$source_dir/$asset" ]; then live_source=1; fi
  done
fi
if [ -z "$expected" ]; then
  if [ "$live_source" = 0 ] && [ -f "$pin" ]; then
    expected=$(cat "$pin")
  else
    fetch SHA256SUMS "$tmp/sums"
    expected=$(awk -v asset="$file" 'NF == 2 && $2 == asset {print $1; count++} END {if (count != 1) exit 1}' "$tmp/sums") ||
      fail "Missing or duplicate checksum for $file."
  fi
fi
[ -z "$entry_digest" ] || [ "$entry_digest" = "$expected" ] || fail 'Archive binding differs from the selected release.'
case "$expected" in *[!0-9a-f]*|'') fail "Invalid checksum for $file.";; esac
[ "${#expected}" = 64 ] || fail "Invalid checksum for $file."
archive="$cache_root/$expected.archive"
if [ "$live_source" = 0 ] && [ -f "$archive" ] && [ ! -L "$archive" ]; then
  cp "$archive" "$tmp/bundle"
else
  echo "Preparing Year in Review." >&2
  fetch "$file" "$tmp/bundle"
fi
actual=$(hash < "$tmp/bundle")
[ "${actual%% *}" = "$expected" ] || fail "Bundle checksum mismatch for $file."
# Rename whole files within the private directory. Do not open an old pointer or cache entry for writing.
for item in "$archive" "$pin"; do
  [ ! -L "$item" ] && { [ ! -e "$item" ] || [ -f "$item" ]; } || fail "Invalid Faros cache entry: $item"
done
(unset TAR_OPTIONS; tar -xzf "$tmp/bundle" -C "$tmp") >&2
mv -f "$tmp/bundle" "$archive"
"$tmp/faros/runtime/bin/python3.14" -IB -X utf8 "$tmp/manage.py" "$@" --record-scope --archive-digest "$expected" --expect-release "$version" --expect-platform "$target" >&2
if [ "$uninstall" = 0 ] && { [ -z "$core_for" ] || [ -n "$entry_digest" ]; }; then
  scope=$(cat "$tmp/.verified-scope")
  case "$scope" in *[!0-9a-f]*|'') fail 'Invalid installation scope.';; esac
  [ "${#scope}" = 64 ] || fail 'Invalid installation scope.'
  scope_pin="$trust_root/$version-$target-scope-$scope.sha256"
  check_pin "$scope_pin"
  printf '%s\n' "$expected" > "$tmp/scope-pin"
  mv -f "$tmp/scope-pin" "$scope_pin"
fi
if [ "$bound" = 0 ]; then
  printf '%s\n' "$expected" > "$tmp/pin"
  mv -f "$tmp/pin" "$pin"
fi
if [ -n "$core_for" ]; then
  trap - EXIT
  printf '%s\n' "$tmp"
fi
