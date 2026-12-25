"""官方系统默认播放器插件：按包加载、用系统默认程序打开、不参与网页播放。"""

from pathlib import Path
from typing import Any

from pydantic import BaseModel

from mortis.config.models import AppConfig
from mortis.playback.players import PluginPlayerHost
from mortis.plugin_api import PlayerPlugin
from mortis.plugins.registry import PluginRegistry
from tests.fakes import FakeLauncher

ROOT = Path(__file__).resolve().parents[1]
PLUGINS = ROOT / "plugins"
PACKAGE_ID = "mortis_official.system_player"
PLAYER_ID = "system_player"


def _registry() -> PluginRegistry:
    registry = PluginRegistry([(PLUGINS, "builtin")])
    registry.load()
    return registry


def _plugin() -> PlayerPlugin:
    plugin = _registry().player(PLAYER_ID)
    assert plugin is not None
    return plugin


def _host(plugin: PlayerPlugin, values: dict[str, Any], launcher: FakeLauncher) -> PluginPlayerHost:
    app = AppConfig(sources={plugin.id: values})
    return PluginPlayerHost(plugin, launcher, app, lambda _m: None)


def test_official_package_loads_with_system_player() -> None:
    registry = _registry()
    package = registry.get(PACKAGE_ID)
    assert package is not None and package.error is None
    assert package.capabilities == ("player",)
    info = registry.get(PLAYER_ID)
    assert info is not None and info.error is None and info.active
    assert info.parent == PACKAGE_ID
    assert info.capabilities == ("player",)
    assert isinstance(info.plugin, PlayerPlugin)
    assert issubclass(info.plugin.Settings, BaseModel)


def test_system_player_opens_with_default_program() -> None:
    plugin = _plugin()
    launcher = FakeLauncher()
    host = _host(plugin, {}, launcher)
    assert plugin.available(host)
    plugin.play(host, r"D:\电影\m.mkv")
    assert launcher.opened == [r"D:\电影\m.mkv"]
    assert launcher.launched == []


def test_system_player_does_not_do_web_playback() -> None:
    plugin = _plugin()
    assert plugin.stream_kinds == ()
    assert plugin.stream(_host(plugin, {}, FakeLauncher()), r"D:\电影\a.mkv") is None