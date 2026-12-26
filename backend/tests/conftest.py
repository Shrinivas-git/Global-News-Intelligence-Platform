import pytest


@pytest.fixture(autouse=True)
def temporary_database(monkeypatch, tmp_path):
    """Tests never touch the real database."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "s.db"))
