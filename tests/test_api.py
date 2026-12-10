
import pytest
import numpy as np

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import main
from app.db import Base


API = "/api/transcriptions"


# Temporary isolated database
@pytest.fixture
def client(tmp_path, monkeypatch):

    database = tmp_path / "test.db"

    engine = create_engine(
        f"sqlite:///{database.as_posix()}",
        connect_args={"check_same_thread": False}
    )

    TestSession = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False
    )

    Base.metadata.create_all(engine)

    monkeypatch.setattr(main, "SessionLocal", TestSession)
    monkeypatch.setattr(main, "init_db", lambda: None)
    monkeypatch.setattr(main.stt, "get_model", lambda: None)

    try:
        with TestClient(main.app) as test_client:
            yield test_client
    finally:
        engine.dispose()


# Helper function
def create_entry(client, text="VoxScript AI testing"):

    response = client.post(
        API,
        json={
            "text": text,
            "language": "manual"
        }
    )

    assert response.status_code == 201
    return response.json()


# Test 1: Dashboard
def test_homepage(client):

    response = client.get("/")

    assert response.status_code == 200


# Test 2: Create transcription
def test_create_transcription(client):

    item = create_entry(client)

    assert item["text"] == "VoxScript AI testing"
    assert item["language"] == "manual"
    assert "id" in item


# Test 3: List transcriptions
def test_list_transcriptions(client):

    create_entry(client)

    response = client.get(API)

    assert response.status_code == 200
    assert response.json()["total"] == 1


# Test 4: Read transcription
def test_read_transcription(client):

    item = create_entry(client)

    response = client.get(
        f"{API}/{item['id']}"
    )

    assert response.status_code == 200
    assert response.json()["text"] == item["text"]


# Test 5: Update transcription
def test_update_transcription(client):

    item = create_entry(client)

    response = client.put(
        f"{API}/{item['id']}",
        json={"text": "Updated transcription"}
    )

    assert response.status_code == 200
    assert response.json()["text"] == "Updated transcription"


# Test 6: Delete transcription
def test_delete_transcription(client):

    item = create_entry(client)

    response = client.delete(
        f"{API}/{item['id']}"
    )

    assert response.status_code == 204

    response = client.get(
        f"{API}/{item['id']}"
    )

    assert response.status_code == 404


# Test 7: Search transcription
def test_search_transcription(client):

    create_entry(client, "Python programming")
    create_entry(client, "Database management")

    response = client.get(
        API,
        params={"q": "Python"}
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert "Python" in response.json()["items"][0]["text"]


# Test 8: Empty text validation
def test_empty_text(client):

    response = client.post(
        API,
        json={"text": "", "language": "manual"}
    )

    assert response.status_code == 422


# Test 9: Blank text validation
def test_blank_text(client):

    response = client.post(
        API,
        json={"text": "   ", "language": "manual"}
    )

    assert response.status_code == 422


# Test 10: Invalid language
def test_invalid_language(client):

    response = client.post(
        API,
        json={"text": "Hello", "language": "invalid"}
    )

    assert response.status_code == 422


# Test 11: Missing transcription
def test_missing_transcription(client):

    response = client.get(f"{API}/99999")

    assert response.status_code == 404


# Test 12: Pagination
def test_pagination(client):

    create_entry(client, "First entry")
    create_entry(client, "Second entry")
    create_entry(client, "Third entry")

    response = client.get(
        API,
        params={"limit": 2, "offset": 1}
    )

    assert response.status_code == 200
    assert response.json()["total"] == 3
    assert len(response.json()["items"]) == 2
    assert response.json()["items"][0]["text"] == "Second entry"


# Test 13: Database isolation
def test_database_isolation(client):

    response = client.get(API)

    assert response.status_code == 200
    assert response.json()["total"] == 0


# Test 14: WebSocket transcription
def test_websocket_transcription(client, monkeypatch):

    monkeypatch.setattr(
        main.stt,
        "transcribe",
        lambda audio, language: ("Hello world.", "en")
    )

    audio = np.full(
        16000, 1000, dtype=np.int16
    ).tobytes()

    with client.websocket_connect(
        "/ws/transcribe?language=en"
    ) as websocket:

        websocket.send_bytes(audio)
        websocket.send_text("flush")

        result = websocket.receive_json()

        assert result["type"] == "final"
        assert result["text"] == "Hello world."
        assert result["language"] == "en"

        done = websocket.receive_json()
        assert done["type"] == "done"

    response = client.get(API)

    assert response.json()["total"] == 1


# Test 15: Ignore silent audio
def test_silent_audio(client, monkeypatch):

    def unexpected_transcription(*args):
        pytest.fail("Silent audio should not be transcribed")

    monkeypatch.setattr(
        main.stt,
        "transcribe",
        unexpected_transcription
    )

    audio = np.zeros(
        16000, dtype=np.int16
    ).tobytes()

    with client.websocket_connect(
        "/ws/transcribe?language=en"
    ) as websocket:

        websocket.send_bytes(audio)
        websocket.send_text("flush")

        result = websocket.receive_json()

        assert result["type"] == "done"

    response = client.get(API)

    assert response.json()["total"] == 0


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 201}, {"offset": -1}])
def test_invalid_pagination(client, params):
    assert client.get(API, params=params).status_code == 422


def test_blank_update_preserves_original(client):
    item = create_entry(client)
    url = f"{API}/{item['id']}"
    assert client.put(url, json={"text": "   "}).status_code == 422
    assert client.get(url).json()["text"] == item["text"]


def test_delete_missing_transcript(client):
    assert client.delete(f"{API}/99999").status_code == 404
