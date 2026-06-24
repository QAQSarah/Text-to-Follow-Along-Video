# Text-to-Follow-Along-Video — 教学跟读视频生成工具文本转跟读视频文本转跟读视频 

一个离线命令行工具，将纯文本单词列表自动转换为带语音跟读的英语教学视频。

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 将单词列表转换为课程 JSON
python generate.py convert examples/words.txt -o output/lesson.json

# 3. 生成跟读视频
python generate.py generate output/lesson.json -o output/video.mp4
```

## 技术架构

```
words.txt ──► convert ──► lesson.json ──► generate ──► video.mp4
              (text2lesson)               (builder+frames+tts)（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）（text2lesson） （构建器+框架+语音合成）
                                                │
                                     ┌──────────┼──────────┐
                                     ▼          ▼          ▼
                                  parser.py  frames.py  tts.py
                                  (解析JSON)  (渲染画面)  (语音合成)
```

两个独立阶段，通过 JSON 课程文件衔接：

- **convert** — 纯文本 → 结构化课程数据
- **generate** — 课程数据 → 含语音跟读的 MP4 视频

## 使用方式

### 单词列表 → 课程 JSON

```bash
python generate.py convert <input.txt> -o <output.json> [--lookup]
```

- `input.txt` — 单词列表（支持两种格式，见下方说明）
- `--lookup` — 可选，启用 AI 补全音标/释义/例句（需设置 `SILICON_API_KEY`）

### 课程 JSON → 跟读视频

```bash
python generate.py generate <input.json> -o <output.mp4> [--work-dir DIR]
```

- `--work-dir` — 可选，指定临时缓存目录（默认自动创建）

## 支持的文件格式

### 富文本格式（带 emoji 标记）

```
51. back
🎵 /bæk/
📖 n./ad./a./v.
🔍 n. 背部；后面；背面
💬 He felt a sharp pain in his back. (他感到背部一阵剧痛。)
💬 The old photo took her back to her childhood. (这张老照片让她想起了童年。)
```

### 内联格式

```
Dropout n. 丢弃法 Apply dropout to prevent overfitting.（应用丢弃法来防止神经网络中的过拟合。）
Constraint n. 约束 Work within the given constraints of time and budget.（在给定的时间和预算约束内工作。）
```

## 模块详解

### `generate.py` — 命令行入口

定义两个子命令的 CLI 接口。

- 技术：`argparse.subparsers`
- 命令：`convert` 子命令 + `generate` 子命令

### `readalong/text2lesson.py` — 文本转换引擎

将纯文本单词列表解析为格式统一的 JSON 课程文件。

- 解析富文本格式（🎵📖🔍💬 标记），提取音标、词性、中文释义、例句及中文翻译
- 解析内联格式（`Word n. 中文释义 English sentence.（中文翻译）`）
- 自动分离例句中的英文和括号内的中文翻译
- 处理跨行片段的括号内容合并
- 可选 AI 补全（硅基流动 API，模型 `deepseek-ai/DeepSeek-V4-Flash`）
- 技术：`re` 正则表达式、`openai` SDK、双解析器架构、手动状态机

### `readalong/parser.py` — JSON 解析器

定义数据模型并解析 JSON 课程文件。

- 支持纯数组和带 `title/settings` 的外层结构
- 自动去注释、去尾部逗号
- 技术：`dataclasses`、`json`

### `readalong/tts.py` — 语音合成

将文本转为 MP3 音频。

- 中英文双引擎（默认英文 `en-US-JennyNeural`，中文 `zh-CN-XiaoxiaoNeural`）
- 内置重试（6 次指数退避）和请求间隔控制
- 输出文件缓存
- 技术：`edge-tts`、`asyncio`

### `readalong/frames.py` — 画面渲染

为每个阶段生成 1920×1080 的深色主题帧画面。

- 自动换行排版，支持中英文混排
- 分阶段高亮：当前播放内容黄色高亮
- 底部显示阶段指示器（听单词/听释义/请跟读 5s 等）
- 技术：`Pillow`、自动字体检测、自定义换行算法

### `readalong/builder.py` — 视频组装

将 TTS 音频和帧画面组合为完整视频。

- 每个单词的标准流程：听单词 → 跟读单词(5s) → 听中文释义 → 听例句 → 跟读例句(5s)
- 中文释义只朗读不跟读
- 最终编码为 H.264 + AAC 的 MP4
- 技术：`moviepy`、`imageio-ffmpeg`

## 设计决策

| 决策 | 原因 |
|------|------|
| 离线为主，AI 补全为辅 | `--lookup` 默认关闭，避免外部依赖 |
| 中文只朗读不跟读 | 学习目标为英文，中文释义仅辅助理解 |
| 5 秒跟读间隔 | 给学习者充足的跟读反应时间 |
| 深色 UI（#0f172a） | 降低屏幕录制时的光晕干扰 |

## 环境变量

仅在使用 `--lookup` 时需要：

```bash
# Windows PowerShell
$env:SILICON_API_KEY='your-api-key'

# Windows CMD
set SILICON_API_KEY=your-api-key
```

## 依赖

| 包 | 用途 |
|----|------|
| `edge-tts` | Microsoft Edge 在线语音合成 |
| `moviepy` | 视频剪辑与合成 |
| `Pillow` | 帧画面渲染 |
| `imageio-ffmpeg` | FFmpeg 编解码后端 |
| `openai` | 硅基流动 API 调用（可选） |
