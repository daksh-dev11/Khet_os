from app.config import load_settings


def test_allowed_origins_parse_comma_separated_values(monkeypatch):
    monkeypatch.setenv(
        "ALLOWED_ORIGIN",
        "https://app.example, https://admin.example,, ",
    )
    assert load_settings().allowed_origins == [
        "https://app.example",
        "https://admin.example",
        "https://khet-os-two.vercel.app",
    ]
