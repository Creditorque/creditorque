#!/bin/sh
# Increment an A.B.C version file and print the snapshot stem <YYYYMMDDTHHMM>_v<A.B.C> (US Eastern).
# Usage: sh scripts/bump_version.sh <version-file> major|minor|patch
set -eu
file=$1
part=$2
ver=$(cat "$file")
echo "$ver" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$' || { echo "not A.B.C: $ver" >&2; exit 2; }
IFS=. read -r a b c <<EOF
$ver
EOF
case $part in
  major) a=$((a + 1)); b=0; c=0 ;;
  minor) b=$((b + 1)); c=0 ;;
  patch) c=$((c + 1)) ;;
  *) echo "PART must be major, minor or patch" >&2; exit 2 ;;
esac
echo "$a.$b.$c" > "$file"
echo "$(TZ=America/New_York date +%Y%m%dT%H%M)_v$a.$b.$c"
