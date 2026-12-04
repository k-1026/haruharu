-- 자동 계산 도보 이동시간 표 (이동캐시.py가 읽음). Supabase > SQL Editor에 붙여 넣고 한 번 실행한다.
-- 출발→도착 한 쌍에 한 줄. 사람이 확인한 공식 이동표(CSV)를 대신하지 않는 임시 값이다.
create table if not exists public.travel_auto (
  from_place   text        not null,                 -- 출발 장소명(장소 CSV의 장소명 그대로)
  to_place     text        not null,                 -- 도착 장소명
  walk_min     integer     not null check (walk_min > 0),  -- 도보 분
  distance_m   integer,                              -- OSM 도보 거리(m)
  method       text        not null default 'OSM 거리×1.2', -- 계산 방식
  computed_at  timestamptz not null,                 -- 계산일 (90일 지나면 앱이 쓰지 않음)
  check_status text        not null default '자동'
               check (check_status in ('자동', '확인 권장', '사람확인')), -- 13~22분은 확인 권장
  primary key (from_place, to_place)
);

-- 배포 앱은 공개 키(anon)로 읽기만 한다. 쓰기·지우기는 Supabase 화면(관리자)에서만.
alter table public.travel_auto enable row level security;
drop policy if exists "travel_auto 읽기" on public.travel_auto;
create policy "travel_auto 읽기" on public.travel_auto for select to anon using (true);
