"""화면 알림 통로(12/01): 저장이 끝난 값을 '어느 화면의 어느 칸이 이 값이 됐다'는 이벤트로 브라우저에 보낸다.

원리
1. 도구가 먼저 파일(기획_진행.json 등)에 값을 저장한다.
2. 이벤트를 이 버스에 올린다: ui.navigate(옮겨 갈 화면) · ui.patch(대상 칸·단계·바뀐 값)
   · agent.status(진행 상황 전체) · agent.item(일하기 시작한 에이전트 한 줄).
3. 담당자 화면은 열릴 때 /api/events(SSE: 서버가 계속 글을 흘려 보내는 연결)에 한 번 붙어 계속 듣는다.
4. 화면은 받은 값을 도착 순서대로 한 글자씩 채워 보여 준다. 서버도 재생 시간만큼 잠깐 기다려 속도를 맞춘다.

화면은 이미 저장된 값을 다시 보여 줄 뿐이라 화면과 파일이 어긋나지 않고, 새로고침해도 같은 값이 나온다.
"""
import json
import queue
import threading
import time
from collections import deque

# 화면 plan.js의 타이핑 속도와 같게 맞춘다(글자당 0.035초, 칸 사이 0.25초)
글자초 = 0.035
칸사이초 = 0.25


class 알림버스:
    def __init__(self, 보관=400):
        self._잠금 = threading.Lock()
        self._구독 = set()
        self._번호 = 0
        self._최근 = deque(maxlen=보관)   # 연결이 잠깐 끊겼다 다시 붙을 때(Last-Event-ID) 놓친 것을 다시 보낸다

    def 보내기(self, 종류, 값):
        with self._잠금:
            self._번호 += 1
            사건 = {'id': self._번호, '종류': 종류, '값': 값}
            self._최근.append(사건)
            for q in list(self._구독):
                try:
                    q.put_nowait(사건)
                except queue.Full:
                    pass   # 너무 밀린 연결은 건너뛴다(화면은 진행 상황 조회로 다시 맞춘다)
        return 사건

    def 구독(self, 마지막=None):
        q = queue.Queue(maxsize=2000)
        with self._잠금:
            if 마지막 is not None:
                for 사건 in self._최근:
                    if 사건['id'] > 마지막:
                        q.put_nowait(사건)
            self._구독.add(q)
        return q

    def 해지(self, q):
        with self._잠금:
            self._구독.discard(q)

    def 연결수(self):
        with self._잠금:
            return len(self._구독)


버스 = 알림버스()


def 재생시간(값들):
    return sum(len(str(v)) for v in 값들) * 글자초 + len(값들) * 칸사이초


def 맞춰기다리기(값들, 최대=6.0, 버스=버스):
    """화면이 연결돼 있을 때만, 화면이 글자를 다 채울 만큼 잠깐 기다린다(최대 몇 초)."""
    if 버스.연결수():
        time.sleep(min(재생시간(값들), 최대))


def sse글(사건):
    data = json.dumps(사건['값'], ensure_ascii=False)
    return f"id: {사건['id']}\nevent: {사건['종류']}\ndata: {data}\n\n"
