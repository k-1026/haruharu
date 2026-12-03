# Vercel · Supabase 데이터 설계도 (초안, 2026-12-01)

> 상태(12/03): **연결 시작.** ① 이동시간 표 `travel_auto` 연결·93구간 올림·앱 읽기 확인. ② 기획 기록은 4절 표 11개 대신 **'파일 그대로 복사'** 방식(사용자 결정)으로 표 `run_files` 하나에 runs 폴더 파일을 경로·내용 그대로 복사한다(`app/공통/원격보관.py`, 표 `app/공통/기록복사_supabase표.sql`). 저장·되살리기·지우기·12MB 파일을 실제 Supabase로 확인. 4절 표 나누기는 나중 일로 남긴다. Vercel 올리기·로그인은 아직.
> 배포처(12/03 사용자 결정): **Vercel 대신 Railway 무료판.** 이유: AI가 2~3분 뒤에서 일하는 지금 구조는 요청마다 켜졌다 꺼지는 Vercel에서 끊길 위험이 커서 실행 구조를 새로 짜야 하지만, 계속 켜 두는 Railway는 지금 서버를 거의 그대로 올릴 수 있다. 무료판은 월 1달러어치라 오래 켜 두면 멈출 수 있음(사용자 알고 선택). 배포 서버 AI는 Gemini(`AI_PROVIDER=gemini`). 직원 화면은 팀 공용 비밀번호로 잠그고(`app/서버/입구잠금.py`, Supabase 로그인은 나중), 관광객 화면은 열어 둔다. 설정: `Dockerfile`·`railway.json`·`requirements.txt`.
> 처음 상태(12/01): 설계만. 계정·요금제·로그인 방식은 미정이었다.
> 목적: 나중에 Vercel(웹 서비스를 인터넷에 올려 주는 곳)과 Supabase(인터넷에 있는 데이터 창고, Postgres 방식)로 옮길 때 헤매지 않도록, **지금 무엇을 어디에 저장하는지**와 **어느 표로 옮길지**를 미리 적어 둔다.

## 1. 왜 옮겨야 하나

| 지금 | Vercel에 올리면 | 그래서 |
|---|---|---|
| 코스·기록을 `app/runs/` 폴더에 파일로 저장 | 서버가 쓴 파일이 금방 사라진다 | 기록은 Supabase 표에 저장해야 한다 |
| 업로드 자료·최종 파일도 폴더에 저장 | 위와 같다 | 파일은 Supabase Storage(파일 창고)에 둔다 |
| 같은 컴퓨터 하나에서 서버를 켜 둠 | 요청 하나마다 잠깐 켜졌다 꺼진다 | 오래 걸리는 AI 실행은 따로 다뤄야 한다(5절) |

## 2. 지금 저장하는 것 → 옮길 곳

| 지금 저장하는 것 (현재 위치) | 옮길 곳 | 비고 |
|---|---|---|
| 기획 한 건의 목표·조건·희망·실행정책·한도 (`runs/기획/<기록id>/기획기록.json`) | 표 `plans` | 조건처럼 모양이 자주 바뀌는 칸은 통째로 JSON 칸에 넣는다 |
| A/B 코스안의 버전들 (`기획기록.json`의 `코스안`) | 표 `course_versions` | 버전은 지우지 않고 쌓는다(원칙: 저장 버전 보존) |
| 직원이 고른 안·확정 이력 (`선택`, `홍보코스확정`, `홍보코스확정이력`) | 표 `course_confirmations` | 최신 확정 = 가장 마지막 행 |
| 수요 근거 (`근거`) | 표 `evidence` | 출처 ID·원문 수치를 그대로 보존 |
| 경고 (`경고`) | 표 `warnings` | 직원 검토용. 홍보·구매자 화면에는 안 나감 |
| 결정 이력·AI 실행 기록 (`결정이력`, `실행`) | 표 `decision_log`, `agent_runs` | AI 호출 수·걸린 시간 측정에도 씀 |
| 단계별 중간 결과 (`runs/<실행>/<회차>/…` 의 1~4단계 json·md) | 표 `stage_outputs` | 단계·파일 이름·내용(JSON 또는 글)으로 한 행씩 |
| 홍보 생성 결과 (`홍보_<시각>/` 폴더) | 표 `promotions` + `stage_outputs` | 관광객 링크의 `c=` 값을 `promotions.public_id`로 |
| 직원이 올린 기관 자료 원본 | Storage 칸 `uploads` | 표에는 파일 위치와 이름만 |
| 최종 제출 파일·홍보물 묶음·이미지 | Storage 칸 `outputs` | 표에는 파일 위치와 이름만 |
| 공용 참조 자료 (`research/data/*.csv`, 장소·운영정보) | **처음엔 그대로 저장소 파일** | 읽기만 하는 자료라 Vercel에서도 문제없음 |
| 이동시간 캐시 (`app/.cache/*.json`, `road-routes.json`) | 표 `route_cache` | 컴퓨터마다 저녁 후보가 달라지는 문제(context 기록)도 함께 풀린다 |
| 관광객의 저녁·밤 선택 (휴대폰 기기 메모) | **옮기지 않음** | 원칙: 선택은 내 화면에만 반영. 서버에 모으지 않는다 |

## 3. 표 구성 (그림)

```
plans (기획 1건)
 ├─ course_versions (A/B 안의 버전들)
 │    └─ course_confirmations (직원이 확정한 안·버전)
 │          └─ promotions (확정 코스로 만든 홍보 · 관광객 링크)
 ├─ evidence (수요 근거)      ├─ warnings (경고)
 ├─ decision_log (결정 이력)  ├─ agent_runs (AI 실행 기록)
 └─ stage_outputs (단계별 중간 결과)
files (Storage 파일 목록: 업로드 원본 · 최종 파일)
route_cache (이동시간 조회 결과, 기획과 무관한 공용)
```

## 4. 표별 칸 (초안)

모든 표에 `id`(자동 번호), `created_at`(만든 시각)이 있다고 본다. `jsonb`는 "JSON을 통째로 넣는 칸"이다.

| 표 | 주요 칸 |
|---|---|
| `plans` | `record_id`(지금의 기록id) · `goal` · `conditions jsonb` · `wishes jsonb` · `original_request jsonb` · `policy jsonb` · `limits jsonb` · `alt_status jsonb` · `progress jsonb` · `version` |
| `course_versions` | `plan_id` · `option_id`(A/B) · `version` · `course jsonb` · `source_run_id` · `author` — (`plan_id`,`option_id`,`version`)은 겹치지 않게 |
| `course_confirmations` | `plan_id` · `option_id` · `version` · `course_name` · `scope` · `confirmed_at` |
| `evidence` | `plan_id` · `evidence_code`(근거ID) · `item` · `raw_value_text` · `value` · `source` · `year` · `limits_note` · `warning` · `extra jsonb` |
| `warnings` | `plan_id` · `warning_code` · `kind` · `message` · `evidence_codes text[]` |
| `decision_log` | `plan_id` · `actor` · `action` · `area` · `target_id` · `reason` · `summary` |
| `agent_runs` | `plan_id` · `agent` · `action` · `target` · `result` · `ai_calls` · `cost_note` |
| `stage_outputs` | `plan_id` · `round`(회차) · `run_id`(통합시험id) · `stage`(1~5) · `name`(지금 파일 이름) · `content jsonb` 또는 `content_text` |
| `promotions` | `plan_id` · `confirmation_id` · `public_id`(관광객 링크 값) · `language` · `tone` · `result jsonb` |
| `files` | `plan_id` · `kind`(upload/output) · `storage_path` · `original_name` · `size` |
| `route_cache` | `from_place` · `to_place` · `mode`(도보/대중교통) · `minutes` · `source` · `checked_on` · `raw jsonb` |

표 이름은 영어 소문자로 적었다. Supabase와 코드에서 한글 이름은 따옴표가 늘 필요해 실수가 잦기 때문이다. 화면·문서에는 한글 이름을 쓴다(팀 확인 필요).

## 5. 옮길 때 걸림돌 (미리 알아 둘 것)

1. **AI 실행 시간.** 지금 코스 전체 생성이 약 2~3분 걸린다. Vercel은 요청 하나가 오래 걸리면 끊는다(요금제마다 한도가 다르니 가입 때 확인). 방법 후보: 시간 줄이기 작업 계속 / AI 실행만 오래 켜 두는 작은 서버에 맡기기. **미정.**
2. **비밀값.** AI·카카오·TMAP 열쇠값은 `.env` 대신 Vercel 환경 변수에 넣는다. 저장소에 올리지 않는다.
3. **카카오 지도 주소 등록.** 지금은 `localhost`만 등록돼 있어 Vercel 주소를 카카오에 추가 등록해야 지도가 뜬다.
4. **로그인.** 직원 화면은 아무나 열면 안 된다. Supabase 로그인 기능을 쓸지, 관광객 링크는 로그인 없이 둘지 정해야 한다. **미정.**
5. **동시에 고치기.** 지금은 파일을 임시로 쓰고 바꿔치기하며 재시도한다. 표로 옮기면 `version` 칸으로 "내가 읽은 뒤 누가 고쳤는지"를 확인한다.
6. **기존 기록.** `app/runs/` 안의 지난 기록을 옮길지, 시연용 몇 건만 옮길지 정한다.

## 6. 옮기는 순서 (나중에)

1. **저장 창구 한 곳으로 모으기** — 지금 여러 파일이 각자 `runs` 폴더에 읽고 쓰는 것을 저장 담당 파일 하나로 모은다. 겉동작은 그대로(여전히 파일 저장). 그래야 다음 단계에서 그 한 곳만 바꾸면 된다.
2. **Supabase 표 만들기** — 4절을 SQL(표를 만드는 명령)로 옮긴다.
3. **창구 안쪽만 Supabase로** — 설정 값 하나로 "파일 / Supabase"를 바꿀 수 있게 해 둔다. 시연이 깨지지 않게 하기 위해서다.
4. **Vercel에 올리기** — 환경 변수·카카오 주소 등록.
5. **시험** — 새 기획 생성 → 수정 → 확정 → 홍보 → 관광객 링크까지 한 바퀴.

## 7. 결정 (2026-12-02 사용자 결정, 팀 확인 전)

| 항목 | 결정 | 이유 |
|---|---|---|
| 요금제 | Vercel·Supabase 모두 **무료로 시작**, 부족하면 그때 올림 | 시연까지는 무료로 충분할 가능성이 큼 |
| AI 실행 장소(5-1) | **Vercel 안에서 먼저 시험**, 끊기면 따로 작은 서버 | 한 곳이라 단순함 |
| 로그인(5-4) | **직원 화면만 로그인**(Supabase 로그인), 관광객 링크는 로그인 없음 | 직원 자료는 보호하고 구매자는 바로 열게 |
| 지난 기록(5-6) | **시연용 몇 건만** 옮김 | 시험 기록이 섞이지 않게 |

## 8. 아직 남은 확인

- Vercel·Supabase 계정 주인(누구 이름으로 만들지)
- 표 이름을 영어로 해도 되는지(4절, 팀 확인)
- 옮길 시연용 기록 목록
