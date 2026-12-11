#!/usr/bin/env bash
# 정기 크롤링(9시·10시·18시)에서 이 한 줄만 돌리면 공개 웹앱이 갱신된다.
#   bash refresh.sh
set -euo pipefail
cd "$(dirname "$0")"

# 미니앱(육아인별체험 모음집) 쪽 인스타 수집분이 새로 쌓였으면 가져온다.
SRC="$(cd .. && pwd)/casting-radar/ig_data.py"
if [ -f "$SRC" ]; then
  cp "$SRC" ig_data.py
fi

python3 build_data.py "$@"

git add -A
if git diff --cached --quiet; then
  echo "변경 없음 — push 생략"
  exit 0
fi
git -c user.email=yesol28@gmail.com -c user.name="예솔" \
  commit -q -m "data: 공고 갱신 $(TZ=Asia/Seoul date '+%F %H:%M')"
git push -q origin main
echo "push 완료: https://yethel.github.io/kids-casting-radar/"
