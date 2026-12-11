#!/usr/bin/env bash
# 저장소가 생긴 뒤 한 번에 올리고 GitHub Pages를 켠다.
set -euo pipefail
cd "$(dirname "$0")"
REPO="${1:-Yethel/kids-casting-radar}"
git remote remove origin 2>/dev/null || true
git remote add origin "https://github.com/${REPO}.git"
git push -u origin main
gh api -X POST "repos/${REPO}/pages" -f 'source[branch]=main' -f 'source[path]=/' >/dev/null 2>&1 \
  || gh api -X PUT "repos/${REPO}/pages" -f 'source[branch]=main' -f 'source[path]=/' >/dev/null 2>&1 \
  || echo "(Pages 설정 응답 없음 — 이미 켜져 있는지 확인)"
echo "repo: https://github.com/${REPO}"
echo "pages: https://$(echo "${REPO}" | cut -d/ -f1 | tr 'A-Z' 'a-z').github.io/$(echo "${REPO}" | cut -d/ -f2)/"
