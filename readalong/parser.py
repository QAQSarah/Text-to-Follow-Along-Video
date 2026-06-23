from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class WordItem:
    word: str
    phonetic: str = ""
    meaning: str = ""
    example: str = ""
    example_cn: str = ""


@dataclass
class LessonConfig:
    title: str = "单词跟读"
    subtitle: str = ""
    voice: str = "en-US-JennyNeural"
    cn_voice: str = "zh-CN-XiaoxiaoNeural"
    speech_rate: str = "-10%"
    repeat_pause: float = 5.0
    title_seconds: float = 2.5
    width: int = 1920
    height: int = 1080
    fps: int = 30


def _strip_comments(raw: str) -> str:
    """去掉 txt 中以 # 开头的注释行，便于在 JSON 里写说明。"""
    return "\n".join(line for line in raw.splitlines() if not line.strip().startswith("#"))


def _parse_word(item: dict[str, Any]) -> WordItem:
    word = item.get("word", "").strip()
    if not word:
        raise ValueError("每个单词条目必须包含 word 字段")
    return WordItem(
        word=word,
        phonetic=item.get("phonetic", ""),
        meaning=item.get("meaning", ""),
        example=item.get("example", ""),
        example_cn=item.get("example_cn", ""),
    )


def _config_from_dict(data: dict[str, Any]) -> LessonConfig:
    settings = data.get("settings", {})
    return LessonConfig(
        title=data.get("title", "单词跟读"),
        subtitle=data.get("subtitle", ""),
        voice=settings.get("voice", "en-US-JennyNeural"),
        cn_voice=settings.get("cnVoice", "zh-CN-XiaoxiaoNeural"),
        speech_rate=settings.get("speechRate", "-10%"),
        repeat_pause=settings.get("repeatPauseSeconds", 5.0),
        title_seconds=settings.get("titleSeconds", 2.5),
        width=settings.get("width", 1920),
        height=settings.get("height", 1080),
        fps=settings.get("fps", 30),
    )


def parse_json(raw: str) -> tuple[LessonConfig, list[WordItem]]:
    """解析 JSON 字符串。支持纯单词数组，或带 title/settings 的外层对象。"""
    cleaned = _strip_comments(raw)
    cleaned = re.sub(r",\s*([\]}])", r"\1", cleaned)
    data = json.loads(cleaned)

    if isinstance(data, list):
        words = [_parse_word(item) for item in data]
        if not words:
            raise ValueError("单词列表不能为空")
        return LessonConfig(), words

    if isinstance(data, dict):
        word_list = data.get("words") or data.get("segments") or []
        if not word_list:
            raise ValueError("JSON 中 words 数组不能为空")
        return _config_from_dict(data), [_parse_word(item) for item in word_list]

    raise ValueError("JSON 根节点必须是单词数组 [...] 或包含 words 字段的对象")


def parse_json_file(path: Path) -> tuple[LessonConfig, list[WordItem]]:
    return parse_json(path.read_text(encoding="utf-8"))
