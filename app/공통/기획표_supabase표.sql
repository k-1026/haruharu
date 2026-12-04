-- 하루하루 기획 기록을 나눠 담는 표 (12/03 사용자 결정: ERD 제출용으로 설계도 표를 실제로 만들고 기록을 채운다)
-- 설계도: inventory/구현계획/Vercel_Supabase_데이터설계_초안_1201.md 2~4절
-- 채우기: python -m app.공통.기획표_채우기   (run_files 표의 기획 기록을 읽어 아래 표에 나눠 담는다. 여러 번 돌려도 같은 결과)
-- 앱은 지금처럼 run_files(파일 그대로 복사)를 쓴다. 아래 표는 run_files에서 만든 정리본이다.
-- Supabase SQL Editor에 통째로 붙여 넣고 Run. 이미 있으면 건너뛴다.

-- 1. 기획 1건 (조건·목표·정책)
create table if not exists public.plans (
  id              text primary key,                 -- 기록id (예: 통합시험_103930_595165)
  season          text,                             -- 계절
  regions         text[] not null default '{}',     -- 지역 (중구·동구)
  languages       text[] not null default '{}',     -- 대상 언어권
  stay            text,                             -- 체류기간 (당일·1박2일)
  goal            text,
  conditions      jsonb not null default '{}',      -- 코스작성조건 등 모양이 자주 바뀌는 조건 전체
  wishes          jsonb not null default '[]',
  policy          jsonb not null default '{}',      -- 실행정책
  limits          jsonb not null default '{}',      -- AI 호출 한도
  alt_status      jsonb not null default '{}',      -- B안 상태
  record_format   int  not null default 1,          -- 기록 형식 버전
  source_path     text references public.run_files(path) on delete set null,  -- 원본 기획기록.json
  created_at      timestamptz
);

-- 2. A/B 안 (같은 기획 안에서 조건을 달리한 안)
create table if not exists public.plan_options (
  plan_id         text not null references public.plans(id) on delete cascade,
  option_id       text not null,                    -- A, B
  description     text,
  changed_conditions jsonb not null default '{}',
  changed_wishes  jsonb not null default '{}',
  author          text,
  created_at      timestamptz,
  primary key (plan_id, option_id)
);

-- 3. 코스 버전 (안마다 버전을 지우지 않고 쌓는다)
create table if not exists public.course_versions (
  id              text primary key,                 -- 기록id:안:버전
  plan_id         text not null references public.plans(id) on delete cascade,
  option_id       text not null,
  version         int  not null,
  source_run      text,                             -- 출처시험id (runs 폴더 안 경로)
  author          text,
  course          jsonb not null,                   -- 코스 전체 (칸·식사·근거·경고)
  created_at      timestamptz,
  unique (plan_id, option_id, version),
  foreign key (plan_id, option_id) references public.plan_options(plan_id, option_id) on delete cascade
);

-- 4. 코스 칸 (장소 한 곳 = 한 줄). 이동시간 표(travel_auto)와 장소 이름으로 이어진다
create table if not exists public.course_stops (
  course_version_id text not null references public.course_versions(id) on delete cascade,
  slot_id         text not null,                    -- 낮-1, 저녁-1 …
  day             int,
  time_slot       text,                             -- 낮·저녁·밤
  place_name      text,
  start_time      text,
  time_kind       text,                             -- 확정·가정
  stay_min        int,
  evidence_codes  text[] not null default '{}',
  primary key (course_version_id, slot_id)
);

-- 5. 식사 칸 (점심 자유권역·저녁 선택형 후보)
create table if not exists public.course_meals (
  course_version_id text not null references public.course_versions(id) on delete cascade,
  slot_id         text not null,                    -- 점심-1, 저녁-1 …
  method          text,                             -- 자유식·선택형 …
  area            text,                             -- 권역
  start_time      text,
  candidates      jsonb not null default '[]',      -- 추천 후보
  meal_cost       text,                             -- 식비 포함 여부
  primary key (course_version_id, slot_id)
);

-- 6. 직원이 확정한 안·버전 (홍보에 쓸 코스). 최신 확정 = confirmed_at이 가장 늦은 줄
create table if not exists public.course_confirmations (
  id              bigint generated always as identity primary key,
  plan_id         text not null references public.plans(id) on delete cascade,
  course_version_id text references public.course_versions(id) on delete set null,
  option_id       text not null,
  version         int  not null,
  course_name     text,
  scope           text,
  confirmed_at    timestamptz,
  is_latest       boolean not null default false
);

-- 7. 수요 근거 (출처 ID·원문 수치를 그대로 보존)
create table if not exists public.evidence (
  plan_id         text not null references public.plans(id) on delete cascade,
  local_id        text not null,                    -- 근거-1 …
  evidence_code   text,                             -- R01 …
  item            text,
  raw_item        text,
  raw_value_text  text,
  value           numeric,
  source          text,
  year            text,
  sample          text,
  limits_note     text,
  warning         text,
  file_row        text,
  primary key (plan_id, local_id)
);

-- 8. 경고 (직원 검토용. 홍보·구매자 화면에는 안 나감)
create table if not exists public.warnings (
  plan_id         text not null references public.plans(id) on delete cascade,
  local_id        text not null,                    -- 경고-1 …
  warning_code    text,                             -- W1 …
  kind            text,
  message         text,
  course_version_id text references public.course_versions(id) on delete set null,  -- 특정 안·버전의 경고일 때
  evidence_codes  text[] not null default '{}',
  primary key (plan_id, local_id)
);

-- 9. 결정 이력 (누가 무엇을 왜 바꿨나)
create table if not exists public.decision_log (
  id              bigint generated always as identity primary key,
  plan_id         text not null references public.plans(id) on delete cascade,
  seq             int  not null,
  at              timestamptz,
  actor           text,
  action          text,
  area            text,
  target_id       text,
  basis           text,
  summary         text,
  unique (plan_id, seq)
);

-- 10. AI·코드 실행 기록 (AI 호출 수 측정)
create table if not exists public.agent_runs (
  plan_id         text not null references public.plans(id) on delete cascade,
  local_id        text not null,                    -- 실행-1 …
  at              timestamptz,
  agent           text,
  action          text,
  target          text,
  reason          text,
  result          text,
  ai_calls        int not null default 0,
  cost_note       text,
  primary key (plan_id, local_id)
);

-- 11. 홍보 (확정 코스로 만든 홍보 · 관광객 링크)
create table if not exists public.promotions (
  id              text primary key,                 -- 홍보id (runs 안 경로)
  public_id       text unique not null,             -- 관광객 링크 /tour?c= 값
  plan_id         text references public.plans(id) on delete cascade,
  course_version_id text references public.course_versions(id) on delete set null,
  course_name     text,
  status          text,
  languages       text[] not null default '{}',
  started_at      timestamptz,
  completed_at    timestamptz,
  source_path     text references public.run_files(path) on delete set null   -- 원본 홍보_진행.json
);

-- 12. 단계별 결과 파일 (1~5단계 결과·홍보 결과). 내용은 run_files에 있고 여기서는 어느 기획·단계인지 이어 준다
create table if not exists public.stage_outputs (
  path            text primary key references public.run_files(path) on delete cascade,
  plan_id         text references public.plans(id) on delete cascade,
  promotion_id    text references public.promotions(id) on delete cascade,
  run_id          text,                             -- 실행 폴더/회차 (예: 20261203_103928/01회차)
  stage           int,                              -- 1~5, 모르면 비움
  name            text not null                     -- 파일 이름
);

-- 찾기 빠르게
create index if not exists course_versions_plan on public.course_versions(plan_id);
create index if not exists course_stops_place on public.course_stops(place_name);
create index if not exists confirmations_plan on public.course_confirmations(plan_id);
create index if not exists stage_outputs_plan on public.stage_outputs(plan_id);
create index if not exists promotions_plan on public.promotions(plan_id);

-- 공개 키로는 못 읽게 잠근다 (서버 비밀 키만 씀). run_files·travel_auto와 같은 방식
alter table public.plans enable row level security;
alter table public.plan_options enable row level security;
alter table public.course_versions enable row level security;
alter table public.course_stops enable row level security;
alter table public.course_meals enable row level security;
alter table public.course_confirmations enable row level security;
alter table public.evidence enable row level security;
alter table public.warnings enable row level security;
alter table public.decision_log enable row level security;
alter table public.agent_runs enable row level security;
alter table public.promotions enable row level security;
alter table public.stage_outputs enable row level security;
