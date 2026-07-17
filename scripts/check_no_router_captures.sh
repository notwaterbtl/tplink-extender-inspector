#!/usr/bin/env bash
set -euo pipefail

found=0
while IFS= read -r path; do
  case "$path" in
    *.har|*.log|*.pcap|*.pcapng|*session*.json|*secrets*.json)
      echo "Refusing release: sensitive-looking file tracked or present: $path"
      found=1
      ;;
  esac
done < <(find . -type f -not -path './.git/*' -print)

if [ "$found" -ne 0 ]; then
  exit 1
fi

echo "No router captures/logs found in repository tree."
