import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_python_files_parse():
    for p in (ROOT / "backend").rglob("*.py"):
        ast.parse(p.read_text(encoding="utf-8"), filename=str(p))


def test_required_files_exist():
    for f in ["compose.yaml", ".gitignore", "backend/Dockerfile", "backend/.dockerignore",
              "backend/requirements.txt", "frontend/Dockerfile", "frontend/.dockerignore"]:
        assert (ROOT / f).exists(), f


SKIP_DIRS = {".git", "venv", ".venv", "node_modules", ".angular", "dist", "__pycache__"}


def test_no_raw_datasets_committed():
    bad = [p for p in ROOT.rglob("*")
           if p.suffix in {".pkl", ".zip", ".parquet"} and not (SKIP_DIRS & set(p.relative_to(ROOT).parts))]
    assert not bad, bad
