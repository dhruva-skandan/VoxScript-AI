
# VoxScript AI

### Multilingual AI-Powered Speech Recognition System

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-green)
![Tests](https://img.shields.io/badge/Tests-21%20Passed-brightgreen)
![Coverage](https://img.shields.io/badge/Coverage-85%25-brightgreen)

Developed for the Procucev technical assignment.

## 1. Project Overview

VoxScript AI is a multilingual speech-to-text web application
that converts spoken English, Hindi and mixed-language speech
into editable text.

The application combines AI-based speech recognition,
WebSocket communication, REST APIs and persistent database
storage through an interactive dashboard.

## 2. Problem Statement

Manual transcription is time-consuming and inefficient,
particularly when speakers frequently switch between
English and Hindi.

VoxScript AI addresses this problem by providing
automated speech recognition, transcript management
and text export capabilities.

## 3. Key Features

- Live speech-to-text transcription
- English and Hindi language modes
- Automatic language detection
- Mixed-language speech recognition
- Silence-based automatic saving
- Audio waveform visualization
- Recording session timer
- Dashboard statistics
- Persistent transcript storage
- Create, read, update and delete operations
- Transcript search
- Clipboard copying
- TXT file export
- REST API documentation
- Automated backend testing

## 4. Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, FastAPI |
| AI Engine | Faster-Whisper |
| Communication | REST API, WebSocket |
| Audio Processing | Web Audio API, NumPy |
| Database | SQLite |
| ORM | SQLAlchemy |
| Validation | Pydantic |
| Server | Uvicorn |
| Testing | Pytest, Pytest-Cov |
| Containerization | Docker configuration |
| Development | Visual Studio Code |

## 5. System Architecture

```mermaid
flowchart TD
    A[User Microphone] --> B[Browser Audio Capture]
    B --> C[16 kHz PCM Audio]
    C --> D[WebSocket Connection]
    D --> E[FastAPI Backend]
    E --> F[Audio and Silence Detection]
    F --> G[Faster-Whisper AI Model]
    G --> H[Generated Transcription]
    H --> I[Live Dashboard]
    H --> J[SQLAlchemy ORM]
    J --> K[SQLite Database]
    I --> L[REST API]
    L --> J
```

## 6. Project Structure

```text
voxscript/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── db.py
│   └── stt.py
├── static/
├── tests/
│   ├── test_api.py
│   └── test_stt.py
├── docs/
│   ├── screenshots/
│   └── testing/
├── requirements.txt
├── requirements-dev.txt
├── Dockerfile
├── docker-compose.yml
├── .gitignore
└── README.md
```

## 7. Installation and Setup

### Prerequisites

- Python 3.12
- Git
- Google Chrome or a compatible browser
- Microphone
- Internet connection for initial dependency and model downloads

### Create a Virtual Environment

Open a terminal inside the voxscript project directory.

```powershell
python -m venv .venv
```

### Activate the Virtual Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### Start the Application

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open the application:

http://127.0.0.1:8000/

Allow microphone access when prompted.

The first startup may take longer because the speech
recognition model may need to be downloaded and loaded.

## 8. Application Screenshots

### Dashboard

![Dashboard](docs/screenshots/dashboard.png)

### Live Speech Recognition

![Live Recording](docs/screenshots/live-recording.png)

### English Transcription

![English](docs/screenshots/english-transcription.png)

### Hindi Transcription

![Hindi](docs/screenshots/hindi-transcription.png)

### Mixed-Language Transcription

![Mixed Language](docs/screenshots/mixed-transcription.png)

### Transcript Library

![Transcript Library](docs/screenshots/transcript-library.png)

## 9. API Documentation

FastAPI provides interactive Swagger documentation at:

http://127.0.0.1:8000/docs

### REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/transcriptions | List and search transcripts |
| POST | /api/transcriptions | Create a transcript |
| GET | /api/transcriptions/{item_id} | Retrieve a transcript |
| PUT | /api/transcriptions/{item_id} | Update a transcript |
| DELETE | /api/transcriptions/{item_id} | Delete a transcript |

### WebSocket Endpoint

```text
/ws/transcribe?language=auto
```

Supported recording language parameters:

- en: English
- hi: Hindi
- auto: Automatic language detection

### Example Create Request

```json
{
  "text": "VoxScript AI database testing.",
  "language": "manual"
}
```

### HTTP Status Codes

| Status | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 204 | Resource deleted |
| 404 | Resource not found |
| 422 | Invalid input |

## 10. Speech Recognition Workflow

1. The browser captures microphone audio.
2. Audio is converted into 16 kHz mono PCM.
3. Audio chunks are transmitted through WebSocket.
4. The backend detects speech and silence using audio energy.
5. Faster-Whisper processes the buffered audio.
6. Partial and final transcription results are generated.
7. Results are displayed on the dashboard.
8. Final transcripts are saved in the database.
9. Users can search, edit, copy, export or delete transcripts.

## 11. Technical Challenges and Solutions

| Challenge | Solution |
|---|---|
| Background noise | RMS-based speech detection |
| Incorrect language recognition | Explicit language modes and automatic detection |
| Processing delays | Buffered audio and background inference |
| Frequent partial inference | Adjusted transcription intervals |
| Premature WebSocket closure | Final audio processing and completion acknowledgement |
| Invalid API requests | Pydantic and backend input validation |
| Transcript persistence | SQLAlchemy database integration |
| Software reliability | Automated API and speech processing tests |

## 12. Automated Testing

Install development dependencies:

```powershell
python -m pip install -r requirements-dev.txt
```

Run all tests:

```powershell
python -m pytest tests -v
```

Generate the code coverage report:

```powershell
python -m pytest tests --cov=app --cov-report=term-missing --cov-report=html
```

### Test Results

| Metric | Result |
|---|---|
| Total automated tests | 21 |
| Passed | 21 |
| Failed | 0 |
| API tests | 15 |
| Speech processing tests | 6 |
| Overall statement coverage | 85% |
| Execution time | 5.95 seconds |
| Warnings | 3 |

### Coverage by Module

| Module | Coverage |
|---|---|
| db.py | 96% |
| main.py | 84% |
| stt.py | 83% |
| Overall | 85% |

### Coverage Report

![Coverage Report](docs/testing/coverage-report.png)

The recorded test run completed successfully with
21 passing tests and 85% backend statement coverage.

Code coverage measures executed source code during testing.
It does not represent speech recognition accuracy.

## 13. Limitations

- Recognition accuracy depends on microphone quality,
  pronunciation and background noise.
- Mixed-language speech may contain transcription errors.
- CPU-based inference can introduce processing delays.
- Automatic language detection may occasionally
  identify an incorrect language.
- Speech recognition accuracy has not been formally
  benchmarked using Word Error Rate.
- Some backend statements remain uncovered by tests.
- FastAPI startup event deprecation warnings remain.
- Docker verification is pending; free Render hosting can have cold starts and ephemeral SQLite storage.

### Render deployment

- Runtime: Python; branch: main.
- Build: `pip install -r requirements.txt`.
- Start: `python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- Environment: `WHISPER_MODEL=tiny`, `WHISPER_DEVICE=cpu`, `WHISPER_COMPUTE=int8`.
- Live demo: https://voxscript-ai-1-0xsy.onrender.com

Free hosting may sleep when idle. SQLite files on ephemeral storage can be lost on restart or redeployment. The tiny model reduces resource requirements but may reduce accuracy. The public demo has no user authentication; avoid sensitive recordings.

## 14. Future Enhancements

- Improve mixed-language recognition accuracy.
- Introduce GPU-accelerated inference.
- Add speaker identification.
- Add AI-powered transcript summarization.
- Support additional Indian languages.
- Introduce authentication and user-specific transcript storage.
- Add audio file upload functionality.
- Measure Word Error Rate using a reference dataset.
- Improve automated test coverage.
- Add production deployment and monitoring.

## 15. Conclusion

VoxScript AI demonstrates the practical integration of
artificial intelligence, web development, audio processing,
asynchronous communication, database management and
automated software testing.

The project provides a functional foundation for multilingual
speech transcription and transcript management.

## Developer

**Dhruva Skandan**

Procucev Technical Assignment

December 2026
