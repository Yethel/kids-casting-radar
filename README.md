# 육아인별체험 모음집

키즈캐스트(kidscast.kr)와 인스타그램에서 모은 육아 체험단·서포터즈·모델 공고를 한 화면에서 보는 정적 웹앱입니다.

- 웹앱: https://yethel.github.io/kids-casting-radar/
- 백엔드 없이 `data.json` 하나로 목록과 상세를 모두 그립니다. 공고를 누르면 대기 없이 요강이 열립니다.
- 홈 화면에 추가하면 앱처럼 열립니다(PWA 매니페스트 + 아이콘).

## 갱신

정기 크롤링(9시·10시·18시)은 이 한 줄이면 끝납니다.

```bash
bash refresh.sh      # 미니앱 쪽 ig_data.py 가져오기 → build_data.py → 커밋 → push
```

직접 돌릴 때:

```bash
python3 build_data.py        # 키즈캐스트 목록·상세 + ig_data.py 를 합쳐 data.json 생성, 새 이미지는 imgs/ 에 저장
python3 build_data.py --no-img
git add -A && git commit -m "data: 공고 갱신" && git push
```

## 파일

| 파일 | 설명 |
| --- | --- |
| `index.html` | 화면 전체(목록·필터·검색·상세 시트·뒤로가기·PWA 메타) |
| `data.json` | 공고 목록 + 상세 필드 전체 |
| `imgs/` | 공고 썸네일(내려받은 사본, 실패하면 원본 주소로 폴백) |
| `build_data.py` | data.json 빌더 |
| `kidscast.py` | 키즈캐스트 목록·상세 파서 |
| `ig_data.py` | 인스타그램 직접 수집분 |
| `seed_data.py` | 초기 스냅샷(홈에서 내려간 공고 보관용) |
| `manifest.json`, `icons/` | PWA |

공개 페이지입니다. 개인정보나 잠금 장치는 넣지 않습니다.
