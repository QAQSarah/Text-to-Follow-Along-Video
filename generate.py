#!/usr/bin/env python3
"""教学跟读视频生成工具。

子命令:
  generate  - 根据 JSON 格式的课程文件生成跟读视频
  convert   - 将纯文本单词列表转换为课程 JSON 格式
"""

from __future__ import annotations

import argparse
from pathlib import Path

from readalong.builder import generate_video
from readalong.text2lesson import convert_text


def _cmd_generate(args: argparse.Namespace) -> None:
    if not args.input.is_file():
        raise SystemExit(f"找不到输入文件: {args.input}")
    out = generate_video(args.input, args.output, work_dir=args.work_dir)
    print(f"视频已生成: {out}")


def _cmd_convert(args: argparse.Namespace) -> None:
    if not args.input.is_file():
        raise SystemExit(f"找不到输入文件: {args.input}")
    out = convert_text(args.input, args.output, lookup=args.lookup)
    print(f"课程文件已生成: {out}")


def main() -> None:
    """
    命令行入口函数，解析子命令并执行对应操作。

    支持 generate（生成视频）和 convert（文本转课程格式）两个子命令。
    """
    parser = argparse.ArgumentParser(
        description="教学跟读视频生成工具：生成跟读视频（generate）或转换单词列表（convert）",
    )
    sub = parser.add_subparsers(dest="command", required=True, title="子命令")

    # generate 子命令
    gen = sub.add_parser("generate", help="根据 JSON 课程文件生成跟读视频")
    gen.add_argument("input", type=Path, help="JSON 格式的课程 txt 文件路径")
    gen.add_argument(
        "-o", "--output", type=Path, default=Path("output/lesson.mp4"),
        help="输出视频路径（默认: output/lesson.mp4）",
    )
    gen.add_argument("--work-dir", type=Path, default=None, help="临时工作目录（调试用）")
    gen.set_defaults(func=_cmd_generate)

    # convert 子命令
    conv = sub.add_parser("convert", help="将纯文本单词列表转换为课程 JSON 格式")
    conv.add_argument("input", type=Path, help="纯文本单词文件路径（每行一个单词）")
    conv.add_argument(
        "-o", "--output", type=Path, default=Path("output/lesson.json"),
        help="输出 JSON 文件路径（默认: output/lesson.json）",
    )
    conv.add_argument(
        "--lookup", action="store_true",
        help="启用在线词典查询，自动补全音标、中文释义和例句",
    )
    conv.set_defaults(func=_cmd_convert)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
