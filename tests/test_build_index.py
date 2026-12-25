"""官方索引生成：schema 2 与社区源目录校验。"""

import json
from pathlib import Path

import pytest

from scripts import build_index

ROOT = Path(__file__).resolve().parents[1]


def test_committed_index_is_schema_2_with_community_sources() -> None:
    index = json.loads((ROOT / "index.json").read_text(encoding="utf-8"))
    assert index["schema"] == 2
    assert isinstance(index["community_sources"], list)
    assert build_index.load_community_sources(ROOT / "community_sources.json") == index[
        "community_sources"
    ]


def test_community_sources_validation(tmp_path: Path) -> None:
    path = tmp_path / "community_sources.json"
    path.write_text(
        json.dumps(
            [
                {
                    "name": "阿马迪斯的插件",
                    "url": "https://example.com/mortis-plugins/index.json",
                    "author": "Amadeus",
                }
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    assert build_index.load_community_sources(path) == [
        {
            "name": "阿马迪斯的插件",
            "url": "https://example.com/mortis-plugins/index.json",
            "author": "Amadeus",
        }
    ]
    for bad in (
        "{}",
        '[{"name": "", "url": "https://example.com/index.json"}]',
        '[{"name": "x", "url": "ftp://example.com/index.json"}]',
        '[{"name": "x", "url": "https://example.com/index.json"},'
        '{"name": "y", "url": "https://example.com/index.json"}]',
    ):
        path.write_text(bad, encoding="utf-8")
        with pytest.raises(build_index.IndexError_):
            build_index.load_community_sources(path)