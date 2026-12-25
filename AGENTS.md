# 莫提斯官方插件仓库

本仓库放莫提斯的官方业务插件、示例、插件测试、插件文档和索引。主仓库 `..\mortis` 只保留插件运行时和 SDK（`src/mortis/plugin_api/`），不带业务插件。

## 目录

- `plugins/`：官方插件，包 id 统一 `mortis_official.<名字>`（`plugins/galgame`、`plugins/system_player`）。
- `examples/plugins/`：第三方风格示例（`hello_source`、`tag_rules`、`web_player`）。
- `docs/`：给插件作者看的《插件规范》《插件开发指南》《事件参考》《打包与导入》。
- `tests/`：插件测试、假宿主和录制响应夹具。
- `scripts/pack_plugin.py`：校验并打包插件 zip。
- `scripts/build_index.py`：重新打包 `plugins/` 下全部插件并生成 `index.json` 和 `dist/*.zip`。
- `index.json`：给莫提斯插件页「检查更新」读取的静态索引（schema = 1，下载地址相对本仓库根解析）。

## 开发与测试

Python 用 `D:\python\envs\python314\python.exe`（或本机装好 mortis 的开发依赖的 Python 3.14 环境）。测试和脚本默认读同级主仓库 `../mortis/src`，可用环境变量 `MORTIS_CORE_SRC` 指定别的 `src` 目录。

```powershell
D:\python\envs\python314\python.exe -m pytest -q
D:\python\envs\python314\python.exe -m ruff check scripts tests plugins examples
```

## 改插件和发索引

- 写或改插件先读 `docs/插件规范.md`，照 `.cursor/skills/mortis-plugin/SKILL.md` 做。
- 插件的包 id、子来源 id、播放 id 和钩子 id 定下后不改；数据类型 id `galgame`、来源 id `bangumi/vndb/ymgal/cngal`、播放 id `system_player`/`galgame_launcher` 保持不变。
- 改完插件把 `plugin.toml` 的 `version` 提上去，运行 `python scripts\build_index.py`，把 `index.json` 和 `dist/` 里的 zip 一起提交；`sha256` 由脚本生成，不手改。
- 插件代码只能 import 标准库、`pydantic` 和 `mortis.plugin_api`；不写 SQL、不建表、不装第三方包。导入的插件和宿主同进程，没有沙箱；更新必须走预览和用户信任确认，不做静默自动更新。