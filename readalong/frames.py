from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from readalong.parser import LessonConfig, WordItem

_FONT_PATHS = [
    Path("C:/Windows/Fonts/msyh.ttc"),
    Path("C:/Windows/Fonts/msyhbd.ttc"),
    Path("C:/Windows/Fonts/times.ttf"),
    Path("/System/Library/Fonts/PingFang.ttc"),
    Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
]


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in _FONT_PATHS:
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size=size)
            except OSError:
                pass
    return ImageFont.load_default()


def _rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_w: int) -> list[str]:
    if not text:
        return []
    words = text.split(" ")
    if len(words) == 1:
        lines, cur = [], ""
        for ch in text:
            nxt = cur + ch
            if draw.textlength(nxt, font=font) <= max_w:
                cur = nxt
            else:
                if cur:
                    lines.append(cur)
                cur = ch
        if cur:
            lines.append(cur)
        return lines

    lines, cur = [], words[0]
    for word in words[1:]:
        nxt = f"{cur} {word}"
        if draw.textlength(nxt, font=font) <= max_w:
            cur = nxt
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


def _draw_centered_block(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    top_y: int,
    font: ImageFont.ImageFont,
    color: tuple[int, int, int],
    width: int,
    gap: int = 12,
) -> int:
    y = top_y
    for line in lines:
        x = (width - draw.textlength(line, font=font)) / 2
        draw.text((x, y), line, font=font, fill=color)
        y += font.size + gap
    return y


def render_title(config: LessonConfig) -> Image.Image:
    img = Image.new("RGB", (config.width, config.height), _rgb("#0f172a"))
    draw = ImageDraw.Draw(img)
    title_font, sub_font, hint_font = _font(80), _font(42), _font(34)
    center = config.height // 2 - (30 if config.subtitle else 0)
    _draw_centered_block(
        draw,
        _wrap(draw, config.title, title_font, config.width - 200),
        center - 40,
        title_font,
        _rgb("#f8fafc"),
        config.width,
    )
    if config.subtitle:
        _draw_centered_block(
            draw,
            _wrap(draw, config.subtitle, sub_font, config.width - 200),
            center + 80,
            sub_font,
            _rgb("#38bdf8"),
            config.width,
        )
    hint = "请准备好，开始单词跟读"
    draw.text(
        ((config.width - draw.textlength(hint, font=hint_font)) / 2, config.height - 120),
        hint,
        font=hint_font,
        fill=_rgb("#94a3b8"),
    )
    return img


def render_word(
    config: LessonConfig,
    item: WordItem,
    index: int,
    total: int,
    *,
    focus: str,
    phase: str,
    countdown: int | None = None,
    override_text: str | None = None,
) -> Image.Image:
    img = Image.new("RGB", (config.width, config.height), _rgb("#0f172a"))
    draw = ImageDraw.Draw(img)
    small = _font(28)
    word_font = _font(88)
    phonetic_font = _font(36)
    meaning_font = _font(34)
    example_font = _font(40)
    cn_font = _font(32)
    badge_font = _font(34)

    draw.text((70, 55), f"第 {index + 1} / {total} 词", font=small, fill=_rgb("#94a3b8"))
    draw.text((70, 90), config.title, font=small, fill=_rgb("#38bdf8"))

    word_color = _rgb("#fbbf24") if focus == "word" and phase == "listen" else _rgb("#f8fafc")
    if focus == "word" and phase == "repeat":
        word_color = _rgb("#fbbf24")

    y = 200
    y = _draw_centered_block(draw, [item.word], y, word_font, word_color, config.width, gap=8)

    if item.phonetic:
        y += 8
        y = _draw_centered_block(draw, [item.phonetic], y, phonetic_font, _rgb("#94a3b8"), config.width)

    if item.meaning:
        y += 16
        meaning_color = _rgb("#fbbf24") if focus == "meaning" and phase == "listen" else _rgb("#38bdf8")
        if focus == "meaning" and phase == "repeat":
            meaning_color = _rgb("#fbbf24")
        # 中文释义阶段使用 override_text（去掉了英文标记），和语音保持一致
        meaning_text = override_text if (focus == "meaning" and override_text) else item.meaning
        y = _draw_centered_block(
            draw,
            _wrap(draw, meaning_text, meaning_font, config.width - 200),
            y,
            meaning_font,
            meaning_color,
            config.width,
        )

    draw.line((160, 480, config.width - 160, 480), fill=_rgb("#334155"), width=2)

    example_color = _rgb("#fbbf24") if focus == "example" and phase in ("listen", "repeat") else _rgb("#e2e8f0")
    y = 520
    if item.example:
        y = _draw_centered_block(
            draw,
            _wrap(draw, item.example, example_font, config.width - 180),
            y,
            example_font,
            example_color,
            config.width,
        )
    if item.example_cn:
        y += 20
        _draw_centered_block(
            draw,
            _wrap(draw, item.example_cn, cn_font, config.width - 180),
            y,
            cn_font,
            _rgb("#94a3b8"),
            config.width,
        )

    if phase == "listen":
        label_map = {"word": "听单词", "meaning": "听释义", "example": "听例句"}
        label = label_map.get(focus, "听单词")
        badge_color = "#fbbf24"
    else:
        prefix_map = {"word": "单词", "meaning": "释义", "example": "例句"}
        prefix = prefix_map.get(focus, "单词")
        label = f"请跟读{prefix} {countdown}s" if countdown else f"请跟读{prefix}"
        badge_color = "#38bdf8"

    bw, bh = 420, 68
    bx, by = (config.width - bw) / 2, config.height - 140
    draw.rounded_rectangle((bx, by, bx + bw, by + bh), radius=34, fill=_rgb(badge_color))
    draw.text(
        (bx + (bw - draw.textlength(label, font=badge_font)) / 2, by + 14),
        label,
        font=badge_font,
        fill=(15, 23, 42),
    )
    return img
