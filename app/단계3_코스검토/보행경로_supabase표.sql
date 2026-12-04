-- TMAP 걷는 길 표 (보행경로.py가 읽고 씀). Supabase > SQL Editor에 붙여 넣고 한 번 실행한다. 여러 번 실행해도 안전하다.
-- 왜: 배포 서버(Railway 등)는 다시 켜질 때 app/.cache/tmap-routes.json이 사라져 같은 길을 TMAP에 또 묻는다.
-- 두 좌표 한 쌍 = 한 줄. 지도 선 그리기용이며 일정의 이동 시간 숫자는 바꾸지 않는다.
create table if not exists public.tmap_routes (
  route_key    text        primary key,                 -- '출발위도,출발경도;도착위도,도착경도' (소수 6자리)
  from_lat     double precision not null,
  from_lng     double precision not null,
  to_lat       double precision not null,
  to_lng       double precision not null,
  points       jsonb       not null,                    -- [[위도,경도], ...] 걷는 길 선
  distance_m   numeric,                                 -- TMAP 총거리(m)
  duration_s   numeric,                                 -- TMAP 총시간(초)
  source       text        not null default 'TMAP 보행자 경로안내',
  fetched_at   timestamptz,                             -- TMAP에서 받은 시각
  updated_at   timestamptz not null default now()       -- 마지막으로 올린 시각
);

-- 공개 키(anon·publishable)로는 읽기·쓰기 모두 막는다(규칙을 만들지 않음).
-- 서버만 비밀 키(SUPABASE_SECRET_KEY)로 읽고 쓴다.
alter table public.tmap_routes enable row level security;
