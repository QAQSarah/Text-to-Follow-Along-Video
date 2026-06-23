from __future__ import annotations

import re
from pathlib import Path

from moviepy import AudioFileClip, ImageClip, concatenate_videoclips

from readalong.frames import render_title, render_word
from readalong.parser import LessonConfig, WordItem, parse_json, parse_json_file
from readalong.tts import synthesize


def _strip_english(text: str) -> str:
    """去除字符串中的英文词性标记和英文单词，只保留中文内容用于中文TTS。"""
    # 去掉纯英文缩写标记，如 "a.", "n.", "v.", "vt.", "aux.", "&", "pl."
    cleaned = re.sub(r"[A-Za-z.\-&]+", "", text)
    # 合并多余空格和分号
    cleaned = re.sub(r"\s+", "", cleaned)
    cleaned = re.sub(r"；+", "；", cleaned)
    return cleaned.strip("；; ")


def _clip(image: Path, duration: float, fps: int, audio: Path | None = None) -> ImageClip:
    clip = ImageClip(str(image)).with_duration(duration)
    clip.fps = fps
    if audio:
        clip = clip.with_audio(AudioFileClip(str(audio)))
    return clip


def _repeat_clips(
    config: LessonConfig,
    item: WordItem,
    index: int,
    total: int,
    work: Path,
    frames: Path,
    focus: str,
    tag: str,
    override_text: str | None = None,
) -> list[ImageClip]:
    pause = config.repeat_pause
    steps = max(int(pause), 1)
    step = pause / steps
    clips: list[ImageClip] = []
    for sec in range(steps, 0, -1):
        img = frames / f"{index:03d}_{tag}_repeat_{sec}.png"
        render_word(
            config, item, index, total, focus=focus, phase="repeat", countdown=sec,
            override_text=override_text,
        ).save(img)
        clips.append(_clip(img, step, config.fps))
    return clips


def _part_clips(
    config: LessonConfig,
    item: WordItem,
    index: int,
    total: int,
    work: Path,
    *,
    focus: str,
    text: str,
    tag: str,
    voice: str | None = None,
    no_repeat: bool = False,
) -> list[ImageClip]:
    if not text.strip():
        return []

    # 中文语音时自动滤掉英文词性标记和代码句点，只朗读纯中文
    display_text = text
    tts_text = text
    if voice and voice.startswith("zh-"):
        tts_text = _strip_english(text)
        if not tts_text.strip():
            tts_text = text
        # 字幕显示纯中文，与语音一致
        display_text = tts_text

    audio = work / f"audio_{index:03d}_{tag}.mp3"
    synthesize(tts_text, audio, voice or config.voice, config.speech_rate)

    with AudioFileClip(str(audio)) as ac:
        listen_dur = float(ac.duration)

    frames = work / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    listen_img = frames / f"{index:03d}_{tag}_listen.png"
    # 字幕使用 display_text（中文语音时已去英文标记），和语音保持一致
    render_word(config, item, index, total, focus=focus, phase="listen",
                override_text=display_text).save(listen_img)

    clips: list[ImageClip] = [_clip(listen_img, listen_dur, config.fps, audio)]
    if not no_repeat:
        clips.extend(_repeat_clips(config, item, index, total, work, frames, focus, tag, override_text=display_text))
    return clips


def _word_clips(
    config: LessonConfig,
    item: WordItem,
    index: int,
    total: int,
    work: Path,
) -> list[ImageClip]:
    clips: list[ImageClip] = []
    clips.extend(
        _part_clips(config, item, index, total, work, focus="word", text=item.word, tag="word")
    )
    if item.meaning:
        clips.extend(
            _part_clips(
                config, item, index, total, work, focus="meaning", text=item.meaning,
                tag="meaning", voice=config.cn_voice, no_repeat=True,
            )
        )
    if item.example:
        clips.extend(
            _part_clips(
                config, item, index, total, work, focus="example", text=item.example, tag="example"
            )
        )
    return clips


def generate_video(
    input_path: Path,
    output: Path,
    *,
    work_dir: Path | None = None,
) -> Path:
    config, words = parse_json_file(input_path)
    return _build(config, words, output, work_dir)


def generate_from_json(
    raw: str,
    output: Path,
    *,
    work_dir: Path | None = None,
) -> Path:
    config, words = parse_json(raw)
    return _build(config, words, output, work_dir)


def _build(
    config: LessonConfig,
    words: list[WordItem],
    output: Path,
    work_dir: Path | None,
) -> Path:
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    work = work_dir or (output.parent / ".work" / output.stem)
    work.mkdir(parents=True, exist_ok=True)

    intro = work / "intro.png"
    render_title(config).save(intro)

    all_clips: list[ImageClip] = [_clip(intro, config.title_seconds, config.fps)]
    total = len(words)
    print(f"共 {total} 个单词，缓存目录: {work}")

    for i, item in enumerate(words):
        print(f"[{i + 1}/{total}] {item.word}")
        all_clips.extend(_word_clips(config, item, i, total, work))

    print("正在合成视频...")
    final = concatenate_videoclips(all_clips, method="chain")
    final.write_videofile(str(output), fps=config.fps, codec="libx264", audio_codec="aac", logger=None)
    final.close()
    for c in all_clips:
        c.close()
    return output
