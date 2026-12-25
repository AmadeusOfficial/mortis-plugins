"""打包官方插件并生成插件索引 index.json（供宿主检查更新和下载安装）。

    python scripts/build_index.py [--output <输出目录>] [--index <索引文件>]
"""

import argparse
import hashlib
import json
import sys
import tomllib
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMUNITY_SOURCES_FILE = "community_sources.json"
try:
    from scripts.pack_plugin import PackError, pack
except ModuleNotFoundError:  # 直接 python scripts/build_index.py 时 scripts 目录在 sys.path 上
    from pack_plugin import PackError, pack

SUMMARIES = {
    "mortis_official.galgame": "Galgame 数据类型、Bangumi/VNDB/月幕/CnGal 元数据来源与游戏启动器",
    "mortis_official.system_player": "用系统默认程序打开视频文件",
}
CHANGELOGS = {
    "mortis_official.galgame": "从主仓库迁出为官方插件包",
    "mortis_official.system_player": "从主仓库迁出为官方插件包",
}


class IndexError_(Exception):
    """索引目录内容不合法。"""


def load_community_sources(path: Path | None = None) -> list[dict[str, str]]:
    """读取官方收录的社区源目录；作者自托管 index.json 和 zip，这里只登记地址。"""
    path = path or ROOT / COMMUNITY_SOURCES_FILE
    if not path.is_file():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise IndexError_(f"{COMMUNITY_SOURCES_FILE} 不是有效的 JSON：{error.msg}") from None
    if not isinstance(raw, list):
        raise IndexError_(f"{COMMUNITY_SOURCES_FILE} 最外层必须是数组")
    result: list[dict[str, str]] = []
    seen: set[str] = set()
    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            raise IndexError_(f"{COMMUNITY_SOURCES_FILE} 第 {index} 项必须是对象")
        name = str(item.get("name", "")).strip()
        url = str(item.get("url", "")).strip()
        author = str(item.get("author", "")).strip()
        if not name:
            raise IndexError_(f"{COMMUNITY_SOURCES_FILE} 第 {index} 项缺少 name")
        if not (url.startswith("http://") or url.startswith("https://")):
            raise IndexError_(
                f"{COMMUNITY_SOURCES_FILE} 第 {index} 项的 url 要以 http:// 或 https:// 开头"
            )
        if url in seen:
            raise IndexError_(f"{COMMUNITY_SOURCES_FILE} 里的 url 不能重复：{url}")
        seen.add(url)
        result.append({"name": name, "url": url, "author": author})
    return result


def build(output: Path, index_path: Path) -> list[dict]:
    plugins_dir = ROOT / "plugins"
    entries: list[dict] = []
    output.mkdir(parents=True, exist_ok=True)
    for folder in sorted(
        path for path in plugins_dir.iterdir() if (path / "plugin.toml").is_file()
    ):
        result = pack(folder, output)
        manifest = tomllib.loads((folder / "plugin.toml").read_text(encoding="utf-8-sig"))
        mortis = manifest.get("mortis", {})
        download = result.path.resolve().relative_to(ROOT.resolve()).as_posix()
        entries.append(
            {
                "id": result.plugin_id,
                "name": result.name,
                "summary": SUMMARIES.get(result.plugin_id, ""),
                "author": "Mortis Official",
                "version": result.version,
                "api_version": mortis.get("api_version", 1),
                "min_mortis_version": mortis.get("min_mortis_version"),
                "official": True,
                "download": download,
                "sha256": hashlib.sha256(result.path.read_bytes()).hexdigest(),
                "changelog": CHANGELOGS.get(result.plugin_id, ""),
            }
        )
    index = {
        "schema": 2,
        "updated_at": datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "plugins": entries,
        "community_sources": load_community_sources(),
    }
    index_path.write_text(
        json.dumps(index, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return entries


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description="打包官方插件并生成 index.json")
    parser.add_argument("--output", type=Path, default=ROOT / "dist", help="zip 输出目录")
    parser.add_argument("--index", type=Path, default=ROOT / "index.json", help="索引文件路径")
    args = parser.parse_args(argv)
    try:
        entries = build(args.output, args.index)
    except (PackError, IndexError_) as error:
        print(f"生成索引失败：{error}", file=sys.stderr)
        return 1
    print(f"已生成 {args.index}：{len(entries)} 个插件")
    for entry in entries:
        print(
            f"- {entry['id']} {entry['version']} -> {entry['download']} "
            f"(sha256 {entry['sha256'][:16]}…)"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())