# 하루하루 배포 서버(Railway). 내 컴퓨터와 같은 Python 3.15로 지금 서버를 그대로 띄운다.
FROM python:3.15-slim
ENV PYTHONUTF8=1 PYTHONUNBUFFERED=1 LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# PORT는 Railway가 정해 준다. 켤 때마다 좌표 찾기·길 모으기(바깥 API)는 하지 않는다.
CMD ["python", "-m", "app.서버.관리자조회", "--자동수집끄기"]
