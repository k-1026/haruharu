-- 기획 기록 복사본 표 (원격보관.py가 쓰고 읽음). Supabase > SQL Editor에 붙여 넣고 한 번 실행한다.
-- app/runs 폴더의 파일 하나 = 한 줄. 경로는 runs 폴더 안쪽 경로 그대로(예: 기획/통합시험_…/기획기록.json).
-- 설계도: inventory/구현계획/Vercel_Supabase_데이터설계_초안_1201.md 6절 ('파일 그대로 복사' 방식, 12/03 사용자 결정)
create table if not exists public.run_files (
  path        text        primary key,                     -- runs 폴더 안쪽 경로
  encoding    text        not null default 'utf8'
              check (encoding in ('utf8', 'base64')),      -- 글 파일은 utf8, 압축·엑셀 같은 파일은 base64
  content     text        not null,                        -- 파일 내용
  size        bigint      not null check (size >= 0),      -- 원래 파일 크기(바이트)
  updated_at  timestamptz not null default now()           -- 마지막으로 올린 시각
);

-- 직원 기록이라 공개 키(anon·publishable)로는 읽기·쓰기 모두 막는다(규칙을 하나도 만들지 않음).
-- 서버만 비밀 키(SUPABASE_SECRET_KEY)로 읽고 쓴다. 비밀 키는 화면·저장소에 절대 넣지 않는다.
alter table public.run_files enable row level security;
