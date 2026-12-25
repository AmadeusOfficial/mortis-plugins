"""官方 Galgame 包在宿主里的行为：父停用后子来源状态、设置与 OAuth 回调按子来源 id 保留。"""

from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from fastapi.testclient import TestClient

from mortis.api.app import create_app
from mortis.plugins.registry import PluginRegistry
from mortis.settings import Settings

ROOT = Path(__file__).resolve().parents[1]
PLUGINS = ROOT / "plugins"
LOCAL = "http://127.0.0.1"
PACKAGE_ID = "mortis_official.galgame"
SOURCE_IDS = ("bangumi", "vndb", "ymgal", "cngal")


def test_disabled_parent_uses_toml_source_name() -> None:
    registry = PluginRegistry([(PLUGINS, "builtin")])
    registry.load(disabled=[PACKAGE_ID])
    ymgal = registry.get("ymgal")
    assert ymgal is not None
    assert ymgal.name == "月幕 Galgame"
    assert ymgal.parent == PACKAGE_ID and not ymgal.active


def test_galgame_source_settings_and_oauth_keep_ids(tmp_path: Path) -> None:
    data = tmp_path / "data"
    app = create_app(Settings(data_dir=data, plugins_dir=PLUGINS), start_worker=False)
    with TestClient(app, base_url=LOCAL) as client:
        settings = client.put(
            "/api/plugins/ymgal", json={"settings": {"client_id": "me", "client_secret": "s"}}
        )
        assert settings.status_code == 200
        raw = client.app.state.config_store.load_config().sources["ymgal"]
        assert raw["client_id"] == "me"

        body = client.get("/api/plugins").json()
        for source_id in SOURCE_IDS:
            entry = next(p for p in body if p["id"] == source_id)
            assert entry["parent"] == PACKAGE_ID
        client.put("/api/plugins/bangumi", json={"secrets": {"app_id": "a", "app_secret": "b"}})
        login = client.get("/api/plugins/bangumi/oauth/login", follow_redirects=False)
        assert login.status_code == 307
        target = urlsplit(login.headers["location"])
        redirect_uri = parse_qs(target.query)["redirect_uri"][0]
        assert redirect_uri == f"{LOCAL}/api/plugins/bangumi/oauth/callback"