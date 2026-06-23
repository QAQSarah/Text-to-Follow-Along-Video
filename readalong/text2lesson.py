"""将纯文本单词列表转换为教学课程 JSON 格式（支持 AI 自动补全）。"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from openai import OpenAI


# 硅基流动 API 配置
SILICON_BASE_URL = "https://api.siliconflow.cn/v1"


def _get_client() -> OpenAI:
    api_key = os.environ.get("SILICON_API_KEY")
    if not api_key:
        raise SystemExit(
            "请设置环境变量 SILICON_API_KEY\n"
            "  PowerShell: $env:SILICON_API_KEY='你的key'\n"
            "  CMD:        set SILICON_API_KEY=你的key"
        )
    return OpenAI(api_key=api_key, base_url=SILICON_BASE_URL)


def _ai_convert(word_text: str) -> list[dict[str, Any]]:
    """调用硅基流动 AI 将文本转换为课程 JSON 格式。

    Args:
        word_text: 原始文本内容

    Returns:
        课程条目列表，每项包含 word/phonetic/meaning/example/example_cn
    """
    client = _get_client()

    system_prompt = """你是英语单词课程数据生成器。请将用户提供的单词文本解析为JSON。

规则：
1. 提取每个单词，过滤掉非单词内容（编号、符号、纯数字等）
2. 对每个单词，补充完整的教学信息：
   - word: 单词本身
   - phonetic: 音标（用 // 包裹）
   - meaning: 中文释义（带词性标注，如 "v. 支持"）
   - example: 英文例句
   - example_cn: 例句的中文翻译
3. 如果原始文本中已包含部分信息，在此基础上补全或修正
4. 注意去重，同一个单词只保留一个条目"""

    resp = client.chat.completions.create(
        model="deepseek-ai/DeepSeek-V3.2",
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": f"请将以下单词列表转换为JSON数组，格式为 [{{\"word\": \"...\", \"phonetic\": \"...\", \"meaning\": \"...\", \"example\": \"...\", \"example_cn\": \"...\"}}]：\n\n{word_text[:8000]}",
            },
        ],
        temperature=0.1,
        max_tokens=8192,
    )

    content = resp.choices[0].message.content
    if not content:
        raise RuntimeError("AI 返回内容为空")

    # 尝试从 markdown 代码块中提取 JSON
    json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", content)
    if json_match:
        content = json_match.group(1).strip()

    # 找到第一个 [ 和最后一个 ]
    start = content.find("[")
    end = content.rfind("]")
    if start != -1 and end > start:
        content = content[start : end + 1]

    data = json.loads(content)
    # AI 可能返回 {"words": [...]} 或直接返回数组
    if isinstance(data, dict):
        data = data.get("words", data.get("segments", list(data.values())[0] if data else []))
    if not isinstance(data, list):
        raise RuntimeError(f"AI 返回格式异常: {type(data).__name__}")

    # 保证字段完整性
    result: list[dict[str, Any]] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        word = (item.get("word") or "").strip()
        if not word:
            continue
        result.append({
            "word": word,
            "phonetic": item.get("phonetic", ""),
            "meaning": item.get("meaning", ""),
            "example": item.get("example", ""),
            "example_cn": item.get("example_cn", ""),
        })
    return result


def words_from_text(text: str) -> list[str]:
    """从文本中提取单词列表，去重并保留顺序。"""
    words: list[str] = []
    seen: set[str] = set()
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line and ord(line[0]) > 0x2000:
            continue
        cleaned = re.sub(r"^\d+\.\s*", "", line)
        first = cleaned.split()[0].strip('"\'.,;:!?') if cleaned else ""
        if not first:
            continue
        word = re.sub(r"[^a-zA-Z.\-]", "", first)
        if word and not word.isdigit() and len(word) <= 80 and word.lower() not in seen:
            seen.add(word.lower())
            words.append(word)
    return words


def _parse_rich_text(text: str) -> list[dict[str, Any]]:
    """解析带音标/释义/例句的富文本格式和内联格式，生成完整课程条目。"""
    entries: list[dict[str, Any]] = []
    seen: set[str] = set()
    current: dict[str, Any] | None = None
    pending_cn: str = ""  # 暂存因换行未闭合的括号内中文

    lines = text.splitlines()
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        i += 1
        if not stripped or stripped.startswith("#"):
            continue

        # 阶段 1：富文本格式（以编号开头）
        num_word_match = re.match(r"^\d+[\.\s]+\s*([A-Za-z][A-Za-z0-9.\-]*)", stripped)
        if num_word_match:
            _flush_entry(entries, seen, current)
            word = num_word_match.group(1)
            current = {"word": word, "phonetic": "", "meaning": "", "example": "", "example_cn": ""}
            pending_cn = ""
            continue

        # 阶段 1：富文本 - emoji 标记行（仅匹配真正的 emoji，不匹配中文）
        if stripped and ord(stripped[0]) > 0xFFFF:
            if not current:
                current = {"word": "", "phonetic": "", "meaning": "", "example": "", "example_cn": ""}
            if stripped.startswith("🎵"):
                current["phonetic"] = stripped[1:].strip().strip("🎵").strip()
            elif stripped.startswith("📖"):
                pos = stripped[1:].strip().strip("📖").strip()
                if pos:
                    current["meaning"] = pos
            elif stripped.startswith("🔍"):
                meaning = stripped[1:].strip().strip("🔍").strip()
                if meaning:
                    current["meaning"] = meaning if not current.get("meaning") else meaning
            elif stripped.startswith("💬"):
                _parse_example_line(current, stripped)
            pending_cn = ""
            continue

        # 💬 行的续行 — 括号内的中文翻译在下一行
        if pending_cn:
            # 仅当下一行以中文开头时才尝试匹配闭合括号
            if re.match(r"^[\u4e00-\u9fff]", stripped):
                close_match = re.search(r"^([^）)]*[）)])\s*", stripped)
                if close_match:
                    current["example_cn"] = (current["example_cn"] + " " + pending_cn + close_match.group(1)).strip()
                    rest = stripped[close_match.end():].strip()
                    if rest:
                        if re.match(r"^[A-Za-z]", rest):
                            current["example"] = (current["example"] + " " + rest).strip()
                        else:
                            current["example_cn"] = (current["example_cn"] + " " + rest).strip()
                else:
                    pending_cn += stripped
            else:
                # 下一行不是中文续行 → 将 pending_cn 追加到 example_cn
                current["example_cn"] = (current["example_cn"] + " " + pending_cn).strip()
            pending_cn = ""
            continue

        # 阶段 2：内联格式
        inline = _parse_inline_line(stripped)
        if inline:
            _flush_entry(entries, seen, current)
            current = inline
            pending_cn = ""
            continue

        # -- 新增：中文括号起始行 → 直接追加到 example_cn --
        if current and current["word"] and re.match(r"^[（(]", stripped):
            current["example_cn"] = (current["example_cn"] + " " + stripped).strip()
            pending_cn = ""
            continue

        # 纯英文字母行 — 可能是新单词行或例句续行
        if current and current["word"] and re.match(r"^[A-Za-z]", stripped):
            # 检测是否为多行内联格式的新单词开始
            # 条件：无句尾标点，下一行含中文释义
            is_new_word = False
            if not re.search(r"[.?!;:]$", stripped) and i < len(lines):
                nxt = lines[i].strip()
                # 词性+中文 或 纯中文（且当前行简短）
                if re.match(r"(?:n\.|v\.|a\.|ad\.|prep\.|conj\.|pron\.|art\.|int\.|adj\.|adv\.|modal v\.|det\.|num\.|pl\.)\s", nxt) and re.search(r"[\u4e00-\u9fff]", nxt):
                    is_new_word = True
                elif re.match(r"^[\u4e00-\u9fff]", nxt) and not re.search(r"[A-Za-z]", nxt) and len(stripped.split()) <= 3:
                    is_new_word = True
            if is_new_word:
                _flush_entry(entries, seen, current)
                current = {"word": stripped, "phonetic": "", "meaning": "", "example": "", "example_cn": ""}
                pending_cn = ""
                continue

            # 检查是否为词性+中文释义行（新单词后的第一行）
            if current and not current.get("meaning") and not current.get("example"):
                pos_cn = re.match(r"((?:n\.|v\.|a\.|ad\.|prep\.|conj\.|pron\.|art\.|int\.|adj\.|adv\.|modal v\.|det\.|num\.|pl\.)\s*)([\u4e00-\u9fff].*)", stripped)
                if pos_cn:
                    current["meaning"] = stripped
                    continue

            # 例句续行
            current["example"] = (current["example"] + " " + stripped).strip()
            continue

        # 中文行 — 可能是释义、例句翻译续行、或未闭合括号续行
        if current and current["word"] and re.match(r"^[\u4e00-\u9fff]", stripped):
            # 新条目且还没有释义和例句 → 当作中文释义
            if not current.get("meaning") and not current.get("example"):
                current["meaning"] = stripped
            # 检查是不是例句末尾括号内的翻译续行
            elif current["example"] and re.search(r"（[^）]*$|\([^)]*$", current["example"]):
                pending_cn = stripped
            else:
                current["example_cn"] = (current["example_cn"] + " " + stripped).strip()
            continue

    # 处理最后挂起的 pending_cn
    if pending_cn and current:
        current["example_cn"] = (current["example_cn"] + " " + pending_cn).strip()
    _flush_entry(entries, seen, current)

    # 后处理：将 example 中括号内的中文剥离到 example_cn
    _separate_example_cn(entries)

    # 清理空字段
    for entry in entries:
        for key in ("phonetic", "meaning", "example", "example_cn"):
            if not entry.get(key):
                entry[key] = ""

    return entries


def _separate_example_cn(entries: list[dict[str, Any]]) -> None:
    """将 example 中 ()/（）内的中文剥离到 example_cn。

    处理：
      "He felt a sharp pain. (他感到一阵剧痛。)"
      → example: "He felt a sharp pain.", example_cn: "他感到一阵剧痛。"
    """
    for entry in entries:
        example = entry.get("example", "")
        if not example:
            continue

        parts: list[str] = []  # 英文部分
        cn_parts: list[str] = [entry.get("example_cn", "")] if entry.get("example_cn") else []

        pos = 0
        while pos < len(example):
            # 查找 (
            open_p = example.find("(", pos)
            open_c = example.find("（", pos)
            open_idx = -1
            close_char = ""
            open_char = ""
            if open_p != -1 and (open_c == -1 or open_p < open_c):
                open_idx = open_p
                open_char = "("
                close_char = ")"
            elif open_c != -1 and (open_p == -1 or open_c < open_p):
                open_idx = open_c
                open_char = "（"
                close_char = "）"

            if open_idx == -1:
                # 没有更多括号
                parts.append(example[pos:])
                break

            # 括号前的内容（英文或其他非中文）
            before = example[pos:open_idx]
            parts.append(before)

            # 找闭合括号
            close_idx = example.find(close_char, open_idx + 1)
            if close_idx == -1:
                # 没有闭合括号，从 open_idx 到结尾全部视为中文
                rest_part = example[open_idx + 1:]
                if rest_part:
                    cn_parts.append(rest_part.strip())
                break

            inside = example[open_idx + 1 : close_idx]
            # 如果括号内有中文，剥离到 example_cn
            if re.search(r"[\u4e00-\u9fff]", inside):
                cn_parts.append(inside.strip())
            else:
                parts.append(open_char + inside + close_char)
            pos = close_idx + 1

        entry["example"] = " ".join(p for p in parts if p).strip()
        entry["example_cn"] = " ".join(p for p in cn_parts if p).strip()


def _parse_example_line(current: dict[str, Any], stripped: str) -> None:
    """解析 💬 例句行，提取英中文。"""
    example_text = stripped[1:].strip().strip("💬").strip()
    cn_match = re.search(r"（([^）]+)）$|\(([^)]+)\)$", example_text)
    if cn_match:
        cn_text = cn_match.group(1) or cn_match.group(2)
        eng_text = example_text[: cn_match.start()].strip()
    else:
        cn_text = ""
        eng_text = example_text
    if eng_text:
        current["example"] = (current["example"] + " " + eng_text).strip()
    if cn_text:
        current["example_cn"] = (current["example_cn"] + " " + cn_text).strip()


def _parse_inline_line(line: str) -> dict[str, Any] | None:
    """解析内联格式的单行条目。

    格式: Word (pos.)? 中文释义 English sentence. (中文翻译.)
    格式: Multi Word 中文释义 English sentence.（中文翻译。）

    Returns:
        解析成功返回条目 dict，否则返回 None
    """
    # 单词部分（允许空格、连字符、点）
    word_match = re.match(r"^([A-Za-z][A-Za-z0-9.\-]*(?:\s[A-Za-z][A-Za-z0-9.\-]*)*)\s+", line)
    if not word_match:
        return None
    word = word_match.group(1)

    # 跳过太常见的英文单词（纯英文整行不应视为内联条目）
    # 比如 "Search" "Engine" 等独立单词行
    rest = line[word_match.end():]

    # 检查是否包含中文字符（内联条目的关键特征）
    if not re.search(r"[\u4e00-\u9fff]", rest):
        return None

    # 检查是否包含 "n." "v." "a." 等词性标记
    pos_match = re.match(r"(n\.|v\.|a\.|ad\.|prep\.|conj\.|pron\.|art\.|int\.|adj\.|adv\.|modal v\.|det\.|num\.|pl\.)\s+", rest)
    pos = pos_match.group(1) if pos_match else None
    if pos_match:
        rest = rest[pos_match.end():]

    # 提取中文释义（从中文开头到第一个英文句子或括号翻译）
    cn_end = re.search(r"[A-Za-z]", rest)
    if not cn_end:
        return None
    cn_meaning = rest[:cn_end.start()].strip()
    if not cn_meaning or not re.search(r"[\u4e00-\u9fff]", cn_meaning):
        return None

    # 剩余部分是英文例句 + (中文翻译)
    eng_cn = rest[cn_end.start():].strip()

    # 尝试分离英文和中文翻译
    eng = eng_cn
    cn_trans = ""
    # 中文括号翻译
    m = re.search(r"（([^）]+)）$", eng)
    if m:
        cn_trans = m.group(1)
        eng = eng[:m.start()].strip()
    else:
        m = re.search(r"\(([^)]+)\)$", eng)
        if m:
            cn_trans = m.group(1)
            eng = eng[:m.start()].strip()

    # 拼接完整释义
    full_meaning = (pos + " " + cn_meaning) if pos else cn_meaning

    return {
        "word": word,
        "phonetic": "",
        "meaning": full_meaning,
        "example": eng,
        "example_cn": cn_trans,
    }


def _flush_entry(entries: list, seen: set, current: dict[str, Any] | None) -> None:
    """保存当前条目（如有）。"""
    if current and current.get("word"):
        w = current["word"].lower()
        if w not in seen:
            seen.add(w)
            entries.append(current)
    return


def convert_text(
    input_path: Path,
    output_path: Path,
    *,
    lookup: bool = False,
) -> Path:
    """将纯文本单词列表转换为课程 JSON 文件。

    Args:
        input_path: 输入文本文件路径（每行一个单词）
        output_path: 输出 JSON 文件路径
        lookup: 是否启用 AI 补全（使用硅基流动 API 自动生成音标、中文释义、例句）

    Returns:
        输出文件的路径
    """
    raw = input_path.read_text(encoding="utf-8")

    if lookup:
        print("正在调用 AI 转换...")
        entries = _ai_convert(raw)
        if not entries:
            raise SystemExit("AI 转换未生成任何有效条目")
        print(f"AI 转换完成，共 {len(entries)} 个单词")
    else:
        # 优先尝试解析富文本格式（含音标/释义/例句）
        entries = _parse_rich_text(raw)
        if not entries:
            # 退化为纯单词提取
            word_list = words_from_text(raw)
            if not word_list:
                raise SystemExit("输入文件中没有找到有效的单词")
            entries = [{"word": w} for w in word_list]
        for i, e in enumerate(entries):
            safe = e["word"].encode("ascii", errors="replace").decode("ascii")
            print(f"[{i + 1}/{len(entries)}] {safe}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(entries, ensure_ascii=False, indent=4),
        encoding="utf-8",
    )
    print(f"已生成课程文件: {output_path}（共 {len(entries)} 个单词）")
    return output_path
