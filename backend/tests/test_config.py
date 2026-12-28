from pathlib import Path


def test_settings_env_file_is_anchored_to_backend_directory():
    from app.core.config import BACKEND_ENV_FILE, Settings

    expected = Path(__file__).resolve().parents[1] / ".env"
    assert BACKEND_ENV_FILE == expected
    assert Path(Settings.model_config["env_file"]) == expected


def test_backend_env_example_does_not_contain_live_api_secrets():
    template = Path(__file__).resolve().parents[1] / ".env.example"
    content = template.read_text(encoding="utf-8")

    assert "PASTE_YOUR_SUPABASE_PUBLISHABLE_OR_LEGACY_ANON_KEY_HERE" in content
    assert "sb_secret_" not in content
    assert "sb_publishable_" not in content


def test_supabase_integration_rejects_secret_key_in_public_key_setting(monkeypatch):
    from fastapi import HTTPException
    from app.core.config import settings
    from app.integrations.supabase import _validate_public_api_key

    monkeypatch.setattr(settings, "SUPABASE_ANON_KEY", "sb_secret_do_not_use")
    try:
        _validate_public_api_key()
    except HTTPException as exc:
        assert exc.status_code == 503
        assert "must not contain a Supabase secret key" in exc.detail
    else:
        raise AssertionError("A Supabase secret key must be rejected")
