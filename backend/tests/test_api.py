import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import app

c = app.test_client()


def test_home():
    assert c.get("/").get_json() == {"message": "Welcome to the Flask Backend!"}


def test_hello():
    j = c.get("/api/hello").get_json()
    assert j["status"] == "success" and j["message"] == "Hello from Flask Backend!"


def test_cors_header_for_angular_origin():
    r = c.get("/api/hello", headers={"Origin": "http://localhost:4200"})
    assert r.headers["Access-Control-Allow-Origin"] == "http://localhost:4200"


def test_cors_blocks_other_origin():
    r = c.get("/api/hello", headers={"Origin": "http://evil.example"})
    assert "Access-Control-Allow-Origin" not in r.headers


def test_summary_has_all_models():
    rows = c.get("/api/summary").get_json()["rows"]
    assert [r["model"] for r in rows] == ["Persistence", "KNN", "xLSTM", "LSTM", "Transformer"]
    assert {r["status"] for r in rows} <= {"pass", "fail", "pending"}


def test_persistence_within_tolerance():
    p = next(r for r in c.get("/api/summary").get_json()["rows"] if r["model"] == "Persistence")
    assert p["status"] == "pass" and abs(p["diff_pp"]) <= 1.0


def test_forecast_shape():
    j = c.get("/api/forecast").get_json()
    assert len(j["days"]) == 92 and len(j["actual"][0]) == 24 == len(j["persistence"][0])


def test_replication_results_pass_and_are_complete():
    """Guards the published numbers: all five models within the +/-1.0 pp tolerance over 20 ECs."""
    j = c.get("/api/summary").get_json()
    assert all(r["status"] == "pass" for r in j["rows"]), j["rows"]
    assert all(r["status"] == "pass" for r in j["without_tl"]), j["without_tl"]
    assert set(j["paired_vs_persistence"]) == {"KNN", "xLSTM", "LSTM", "Transformer"}
