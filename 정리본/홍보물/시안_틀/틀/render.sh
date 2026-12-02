#!/bin/sh
# 틀 렌더: course.json → course.js 를 만들고 이미지로 저장한다.
#  카드뉴스 A B E : 이어 보기 strip-X.png, 낱장 png/X-n.png (1080×1350), 썸네일 thumbs/X.png
#  포스터 PA PB PC: 한 장 strip-X.png, 인쇄용 png/X.png (A3·A2 세로 비율, 3배 = 3369×4761), 썸네일
#  스탬프 북 SA SB: 2쪽 펼침 한 장(A4 가로) strip-X.png 1123×794, 인쇄용 png/X.png (3배 3369×2382), 썸네일
#  리플릿 LA LB   : 한 번에 보기 strip-X.png, 면별 인쇄용 png/X-겉면.png · X-안쪽면.png (A4 가로, 3배 = 3369×2382), 썸네일
# 사용: sh render.sh [A B E LA LB PA PB PC SA SB]   (코스 바꿔 보려면: COURSE=course.6.json sh render.sh A)
cd "$(dirname "$0")" || exit 1
CH="/c/Program Files/Google/Chrome/Application/chrome.exe"
base="file:///$(pwd -W)"
src="${COURSE:-course.json}"
{ printf 'window.COURSE='; cat "$src"; printf ';\n'; } > course.js
n=$(( $(grep -o '"time"' "$src" | wc -l) + 2 ))
shot(){ "$CH" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor="$4" --virtual-time-budget=15000 --window-size="$2" --screenshot="$(pwd -W)/$1" "$base/$3" >/dev/null 2>&1; }
for d in ${*:-A B E LA LB}; do
  case "$d" in
    P*)
      shot "strip-$d.png" 1123,1587 "$d.html" 1
      shot "png/$d.png" 1123,1587 "$d.html" 3
      shot "thumbs/$d.png" 1123,1587 "$d.html" 0.25 ;;
    S*)
      shot "strip-$d.png" 1123,794 "$d.html" 1
      shot "png/$d.png" 1123,794 "$d.html" 3
      shot "thumbs/$d.png" 1123,794 "$d.html" 0.25 ;;
    L*)
      shot "strip-$d.png" 1123,1588 "$d.html" 1
      shot "png/$d-겉면.png" 1123,794 "$d.html#0" 3
      shot "png/$d-안쪽면.png" 1123,794 "$d.html#1" 3
      shot "thumbs/$d.png" 1123,794 "$d.html#0" 0.25 ;;
    *)
      shot "strip-$d.png" "$((n*1080)),1350" "$d.html" 1
      for i in $(seq 1 "$n"); do shot "png/$d-$i.png" 1080,1350 "$d.html#$((i-1))" 1; done
      shot "thumbs/$d.png" 1080,1350 "$d.html#0" 0.25 ;;
  esac
done
ls strip-*.png thumbs
