# Real-time Interview Assistant

AI 기반 실시간 면접 보조 시스템. 화상회의 오디오를 캡처하여 실시간으로 음성인식하고, 면접 질문에 대한 답변 제안을 제공합니다.

## Features

- **실시간 음성인식**: Whisper 기반 로컬 STT (한국어/영어 지원)
- **시스템 오디오 캡처**: macOS ScreenCaptureKit 활용
- **AI 답변 제안**: Ollama (로컬) / Claude API 지원
- **면접 유형 감지**: 기술 코딩, 시스템 설계, 행동 면접 자동 인식
- **실시간 UI**: Tauri + React 데스크탑 앱

## Tech Stack

| Component | Technology |
|-----------|------------|
| Desktop App | Tauri 2.0 + React + TypeScript |
| Backend | Python FastAPI + WebSocket |
| STT | faster-whisper (CTranslate2 최적화) |
| VAD | Silero VAD |
| LLM | Ollama (로컬) / Claude API |
| Audio Capture | ScreenCaptureKit (macOS) |

## Prerequisites

- **macOS 13+** (ScreenCaptureKit 지원)
- **Node.js 18+**
- **Python 3.10+**
- **Rust** (Tauri 빌드용)
- **Ollama** (로컬 LLM 사용 시)

## Installation

### 1. Clone & Setup

```bash
git clone <repository>
cd realtime-interview-assistant
```

### 2. Install Frontend Dependencies

```bash
npm install
```

### 3. Install Python Dependencies

```bash
cd src-python
pip install -e .
# 또는 uv 사용
uv pip install -e .
```

### 4. Install Rust (Tauri 빌드용)

```bash
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
```

### 5. (Optional) Install Ollama

```bash
# macOS
brew install ollama

# 모델 다운로드
ollama pull llama3.2
```

## Usage

### 1. Start Python Backend

```bash
cd src-python
python main.py
```

서버가 `http://127.0.0.1:8765`에서 실행됩니다.

### 2. Start Frontend (Development)

```bash
npm run tauri dev
```

### 3. Build for Production

```bash
npm run tauri build
```

## Configuration

환경 변수 또는 `.env` 파일로 설정:

```env
# Server
INTERVIEW_HOST=127.0.0.1
INTERVIEW_PORT=8765
INTERVIEW_DEBUG=false

# Whisper
INTERVIEW_WHISPER_MODEL=base  # tiny, base, small, medium, large-v3
INTERVIEW_WHISPER_DEVICE=auto  # auto, cpu, cuda, mps
INTERVIEW_WHISPER_LANGUAGE=  # en, ko, or empty for auto-detect

# LLM
INTERVIEW_LLM_BACKEND=ollama  # ollama, claude
INTERVIEW_OLLAMA_MODEL=llama3.2
INTERVIEW_CLAUDE_API_KEY=your-api-key
```

## Project Structure

```
├── src/                    # React Frontend
│   ├── components/         # UI Components
│   ├── hooks/              # Custom Hooks
│   ├── stores/             # Zustand Store
│   └── types/              # TypeScript Types
├── src-tauri/              # Tauri Backend (Rust)
├── src-python/             # Python ML Sidecar
│   └── interview_assistant/
│       ├── api/            # FastAPI Routes
│       ├── audio/          # Audio Capture & VAD
│       ├── stt/            # Speech-to-Text
│       ├── llm/            # LLM Integration
│       └── interview/      # Interview Logic
└── package.json
```

## API Endpoints

### WebSocket

- `ws://127.0.0.1:8765/ws/stream` - 실시간 이벤트 스트림

### REST API

- `GET /health` - 헬스 체크
- `POST /api/audio/capture/start` - 오디오 캡처 시작
- `POST /api/audio/capture/stop` - 오디오 캡처 중지
- `POST /api/session/start` - 세션 시작
- `POST /api/session/end` - 세션 종료
- `GET /api/transcript` - 트랜스크립트 조회
- `GET /api/suggestions` - 제안 조회

## License

MIT
