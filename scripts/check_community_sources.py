"""校验官方收录的社区源：community_sources.json 里的每个 index.json 都要可访问且格式合法。

    python scripts/check_community_sources.py

社区源作者自己托管 index.json 和 zip；维护者在合并收录 PR 前跑一遍这个脚本。
"""

import argparse
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pack_plugin  # noqa: F401  # 把主仓库 src 放进 sys.path
from mortis.errors import UserError
from mortis.plugins.store import INDEX_MAX_BYTES, parse_index, resolve_download

try:
    from scripts.build_index import (
        COMMUNITY_SOURCES_FILE,
        ROOT,
        IndexError_,
        load_community_sources,
    )
except ModuleNotFoundError:  # 直接 python scripts/check_community_sources.py
    from build_index import COMMUNITY_SOURCES_FILE, ROOT, IndexError_, load_community_sources

TIMEOUT_SECONDS = 10


def fetch_text(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "Mortis-Plugin-Index-Check/1"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            if response.status != 200:
                raise UserError(f"HTTP {response.status}")
            data = response.read(INDEX_MAX_BYTES + 1)
    except urllib.error.HTTPError as error:
        raise UserError(f"HTTP {error.code}") from None
    except (urllib.error.URLError, TimeoutError) as error:
        raise UserError(f"无法连接（{error}）") from None
    if len(data) > INDEX_MAX_BYTES:
        raise UserError("索引太大（上限 1 MB）")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise UserError("不是 UTF-8 文本") from None


def check_sources(root: Path | None = None) -> int:
    path = (root or ROOT) / COMMUNITY_SOURCES_FILE
    if not path.is_file():
        print(f"找不到 {path}", file=sys.stderr)
        return 1
    try:
        loaded = load_community_sources(path)
    except (IndexError_, OSError, ValueError) as error:
        print(f"{COMMUNITY_SOURCES_FILE} 不合法：{error}", file=sys.stderr)
        return 1
    failures = 0
    for source in loaded:
        name = source["name"]
        url = source["url"]
        try:
            index = parse_index(fetch_text(url))
            for entry in index.plugins:
                resolve_download(entry, url)
        except UserError as error:
            failures += 1
            print(f"✗ {name}（{url}）：{error}", file=sys.stderr)
            continue
        print(f"✓ {name}（{url}）：{len(index.plugins)} 个插件")
    return 1 if failures else 0


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description="校验 community_sources.json 里的社区源")
    parser.parse_args(argv)
    return check_sources()


if __name__ == "__main__":
    sys.exit(main())