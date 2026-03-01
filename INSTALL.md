# 🚀 설치 및 실행 가이드

## 시스템 요구사항

- **Python**: 3.8 이상
- **메모리**: 최소 4GB RAM (8GB 권장)
- **디스크**: 2GB 여유 공간 (딥러닝 모델 포함)
- **웹캠**: 얼굴 촬영용 (선택사항 - 이미지 업로드 가능)
- **운영체제**: Windows, macOS, Linux

## 1단계: 저장소 클론 (또는 다운로드)

```bash
# Git이 있는 경우
git clone [repository-url]
cd PromptFighting

# 또는 ZIP 파일 다운로드 후 압축 해제
```

## 2단계: Python 가상환경 생성 (권장)

### Windows (PowerShell)

```powershell
# 가상환경 생성
python -m venv venv

# 가상환경 활성화
.\venv\Scripts\Activate.ps1

# PowerShell 실행 정책 오류 시:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### macOS / Linux

```bash
# 가상환경 생성
python3 -m venv venv

# 가상환경 활성화
source venv/bin/activate
```

## 3단계: 패키지 설치

```bash
# requirements.txt에서 모든 패키지 설치
pip install -r requirements.txt

# 설치 시간: 약 5-10분 (인터넷 속도에 따라)
```

### 주요 패키지

- **fastapi**: 웹 서버 프레임워크
- **uvicorn**: ASGI 서버
- **deepface**: 얼굴 인식 및 감정 분석
- **tensorflow**: DeepFace 백엔드
- **openai**: GPT API 클라이언트
- **opencv-python**: 이미지 처리

### 문제 해결

**TensorFlow 설치 오류**:
```bash
# CPU 버전으로 설치 (GPU 없을 때)
pip install tensorflow

# M1/M2 Mac의 경우
pip install tensorflow-macos
pip install tensorflow-metal
```

**OpenCV 오류**:
```bash
# 추가 의존성 설치
pip install opencv-python-headless
```

## 4단계: 환경 변수 설정

### OpenAI API 키 발급

1. [OpenAI Platform](https://platform.openai.com/api-keys) 접속
2. 계정 생성 또는 로그인
3. "Create new secret key" 클릭
4. API 키 복사 (한 번만 표시됨!)

### .env 파일 생성

```bash
# .env.example을 .env로 복사
cp .env.example .env

# Windows의 경우
copy .env.example .env
```

### .env 파일 편집

```bash
# 텍스트 에디터로 .env 열기
notepad .env  # Windows
nano .env     # Linux/Mac
```

```
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxx
```

**⚠️ 중요**: `.env` 파일은 절대 GitHub에 업로드하지 마세요!

## 5단계: DeepFace 모델 다운로드

첫 실행 시 DeepFace가 자동으로 모델을 다운로드합니다:

```python
# 수동으로 미리 다운로드하려면
python -c "from deepface import DeepFace; DeepFace.build_model('Emotion')"
```

**다운로드 모델 목록**:
- Emotion detection model (~100MB)
- OpenCV Haar Cascade (포함됨)

## 6단계: 서버 실행

```bash
# 메인 애플리케이션 실행
python main.py
```

**성공 메시지**:
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [xxxxx] using WatchFiles
INFO:     Started server process [xxxxx]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

## 7단계: 브라우저에서 접속

브라우저를 열고 다음 주소로 이동:

```
http://127.0.0.1:8000
```

또는

```
http://localhost:8000
```

## 사용 방법

### 1. 캐릭터 생성

1. 홈페이지에서 **"새 캐릭터 만들기"** 클릭
2. 웹캠으로 얼굴 촬영 또는 이미지 업로드
3. 자기소개 입력 (예: "밝고 긍정적인 성격")
4. **"캐릭터 생성"** 클릭
5. DeepFace 감정 분석 진행 (5-10초)
6. GPT가 캐릭터 생성 (5-10초)

### 2. 캐릭터 확인

- **캐릭터 목록** 페이지에서 생성된 캐릭터 확인
- 감정 분석 결과 (주요 감정, 특성)
- 스탯 (HP, Attack, Defense, Speed)
- 스킬 3개 + 아이템 1개

### 3. 배틀 시작

1. 플레이어 캐릭터 선택
2. **"랜덤 배틀 시작하기"** 또는 상대 선택
3. 턴제 전투:
   - 3개의 스킬 중 선택
   - 아이템 사용 (1회 제한)
4. GPT가 생성하는 실시간 전투 나레이션
5. 승패 결정

## 포트 변경하기

기본 포트 8000이 사용 중인 경우:

```python
# main.py 파일 마지막 줄 수정
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8080)  # 8080으로 변경
```

## 외부 접속 허용 (부스 운영 시)

다른 기기에서 접속하려면:

```python
# main.py
uvicorn.run(app, host="0.0.0.0", port=8000)
```

그 다음 내 IP 주소로 접속:
```
http://192.168.x.x:8000
```

**IP 주소 확인**:

```bash
# Windows
ipconfig

# Mac/Linux
ifconfig
```

## 문제 해결

### 1. DeepFace 에러: "Face could not be detected"

**원인**: 얼굴이 제대로 검출되지 않음

**해결책**:
- 조명이 충분한 곳에서 촬영
- 얼굴을 정면으로
- 이미지 품질 확인 (최소 224×224 픽셀)

**임시 해결**: 코드에서 `enforce_detection=False` 설정됨

### 2. OpenAI API 에러

**401 Unauthorized**:
- API 키가 올바른지 확인
- `.env` 파일이 제대로 로드되었는지 확인

**429 Rate Limit**:
- API 요청 제한 초과
- 잠시 기다린 후 재시도
- 유료 계정으로 업그레이드 필요할 수 있음

**500 Server Error**:
- GPT 모델 문제 (일시적)
- `model="gpt-4o"` → `model="gpt-4"` 변경 시도

### 3. TensorFlow 경고 메시지

```
TensorFlow warnings about GPU/CPU...
```

**무시해도 됨** - 기능에는 영향 없음

GPU가 없으면 정상적으로 CPU로 동작합니다.

### 4. 포트 이미 사용 중

```
ERROR: [Errno 48] Address already in use
```

**해결**:
- 다른 포트 사용 (위 "포트 변경하기" 참조)
- 또는 기존 프로세스 종료

```bash
# Windows
netstat -ano | findstr :8000
taskkill /PID [PID번호] /F

# Mac/Linux
lsof -i :8000
kill [PID번호]
```

### 5. 느린 성능

**DeepFace 분석이 너무 느림**:
- 첫 실행 시 모델 로딩 시간 (1-2분)
- 이후는 빨라짐
- GPU 사용 시 더욱 빠름

**GPT API 응답이 느림**:
- 인터넷 연결 확인
- OpenAI 서버 상태 확인: [status.openai.com](https://status.openai.com)

## 개발 모드

코드 수정 시 자동 재시작:

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

## 로그 확인

자세한 로그 보기:

```bash
# Python 로깅 레벨 설정
export LOG_LEVEL=DEBUG  # Mac/Linux
set LOG_LEVEL=DEBUG     # Windows

python main.py
```

## 성능 벤치마크

### 예상 처리 시간

| 단계 | 시간 | 비고 |
|------|------|------|
| 얼굴 검출 | 0.5-1초 | OpenCV Haar Cascade |
| 감정 분석 | 2-5초 | DeepFace (CPU) |
| GPT 캐릭터 생성 | 3-8초 | GPT-4o API |
| GPT 배틀 나레이션 | 2-5초 | GPT-4o API |

**전체 캐릭터 생성**: 약 10-20초
**배틀 1턴**: 약 5-10초

### GPU 사용 시

- 감정 분석: **0.5-1초** (5배 빠름)
- TensorFlow GPU 설정 필요

## 부스 운영 체크리스트

### 시작 전

- [ ] 인터넷 연결 확인
- [ ] OpenAI API 크레딧 충분한지 확인
- [ ] 웹캠 작동 확인
- [ ] 서버 실행 및 접속 테스트
- [ ] 샘플 캐릭터 2-3개 미리 생성

### 운영 중

- [ ] API 요청 제한 모니터링
- [ ] 느린 응답 시 참가자에게 안내
- [ ] 주기적으로 서버 로그 확인

### 종료 후

- [ ] 개인정보 삭제 (characters.json)
- [ ] 프로필 이미지 삭제 (static/portraits/)

```bash
# 모든 캐릭터 데이터 삭제
rm characters.json
rm -rf static/portraits/*
```

## 백업 및 복원

### 데이터 백업

```bash
# 캐릭터 데이터
cp characters.json characters_backup.json

# 프로필 이미지
cp -r static/portraits static/portraits_backup
```

### 데이터 복원

```bash
cp characters_backup.json characters.json
cp -r static/portraits_backup/* static/portraits/
```

## 고급: Docker로 실행 (선택사항)

```dockerfile
# Dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["python", "main.py"]
```

```bash
# 빌드
docker build -t promptfighting .

# 실행
docker run -p 8000:8000 -v $(pwd)/.env:/app/.env promptfighting
```

## 업데이트

최신 버전으로 업데이트:

```bash
# Git으로 받았을 때
git pull origin main

# 패키지 업데이트
pip install -r requirements.txt --upgrade
```

## 지원

문제가 계속되면:

1. **로그 확인**: 터미널의 에러 메시지 복사
2. **GitHub Issues**: 이슈 등록
3. **문서 참조**: README.md, TECHNICAL.md

---

## 빠른 시작 요약

```bash
# 1. 가상환경 생성 및 활성화
python -m venv venv
source venv/bin/activate  # Mac/Linux
.\venv\Scripts\Activate.ps1  # Windows

# 2. 패키지 설치
pip install -r requirements.txt

# 3. 환경 변수 설정
cp .env.example .env
# .env 파일에 OpenAI API 키 입력

# 4. 서버 실행
python main.py

# 5. 브라우저에서 접속
# http://127.0.0.1:8000
```

## 즐거운 체험 되세요! 🎮⚡

문제가 있으면 위 문제 해결 섹션을 참고하세요.
