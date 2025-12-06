# 技术文档

## 架构设计

### 项目结构

```
podcast_transcript_export/
├── main.py                 # CLI入口
├── config.py               # 配置（cuDNN路径设置）
├── run.sh                  # 启动脚本
├── requirements.txt        # 依赖
├── pyproject.toml          # uv 项目配置
├── src/
│   ├── rss_parser.py      # RSS/OPML解析
│   ├── downloader.py      # 异步音频下载
│   ├── transcriber.py     # WhisperX转录+说话人
│   └── formatter.py       # 输出格式化
├── output/
│   ├── audio/             # 下载的音频
│   └── transcripts/       # 转录文本
└── docs/                  # 文档
```

### 模块说明

| 模块 | 工具 | 用途 |
|------|------|------|
| RSS解析 | feedparser | 解析RSS/OPML提取音频URL |
| 音频下载 | httpx + asyncio | 异步并发下载 |
| 语音识别 | whisperX | 基于faster-whisper，GPU加速 |
| 说话人区分 | pyannote 3.1 | 识别"谁在说话" |
| CLI框架 | typer | 命令行界面 |

## WhisperX 工作流程

WhisperX 是一个整合方案，内部流程分为 4 步：

### 1. Whisper 转录 (faster-whisper 后端)

- 基于 Transformer 的语音识别模型
- 使用 CTranslate2 优化，比原版快 4-10 倍
- RTX 4090 可用 `batch_size=32`, `float16` 精度
- 输出粗粒度的文本和时间戳

### 2. wav2vec2 时间戳对齐

- 将 Whisper 输出的粗粒度时间戳细化到**词级别**
- 解决 Whisper 时间戳不够精确的问题
- 使用预训练的 wav2vec2 模型（中文使用 `wbbbbb/wav2vec2-large-chinese-zh-cn`）

### 3. pyannote 说话人区分

- 通过**声纹特征**区分不同说话人
- 输出: `Speaker 0`, `Speaker 1`, `Speaker 2`...
- 需要 HuggingFace token 授权（模型有使用协议）

### 4. 合并结果

- 将转录文本与说话人标签对应
- 输出最终的转录文件

## 输出格式

### 纯文本 (默认)

```
大家好，欢迎收听本期节目。今天我们来聊一聊人工智能的话题。对，最近这个领域发展非常快。
```

### 带时间戳 (timestamp)

```
[00:00:01] 大家好，欢迎收听本期节目。
[00:00:05] 今天我们来聊一聊人工智能的话题。
[00:00:12] 对，最近这个领域发展非常快。
```

### JSON 格式

```json
{
  "segments": [
    {
      "start": 0.5,
      "end": 3.2,
      "text": "大家好，欢迎收听本期节目。",
      "speaker": null
    }
  ]
}
```

### SRT 字幕格式

```
1
00:00:00,500 --> 00:00:03,200
大家好，欢迎收听本期节目。

2
00:00:03,500 --> 00:00:07,800
今天我们来聊一聊人工智能的话题。
```

## pyannote 授权说明

如果需要使用**说话人区分**功能，需要：

1. 注册 [HuggingFace](https://huggingface.co/) 账号
2. 接受以下模型的使用协议：
   - [pyannote/segmentation-3.0](https://huggingface.co/pyannote/segmentation-3.0)
   - [pyannote/speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1)
3. 创建访问 token: https://huggingface.co/settings/tokens
4. 在转录时通过环境变量传入：

```bash
export HF_TOKEN="your_token_here"
./run.sh main --audio audio.m4a
```

如果不需要说话人区分，可以使用 `--no-diarization` 跳过。

## RSS/OPML 解析

### RSS 格式

RSS (Really Simple Syndication) 是 XML 格式的内容订阅标准。

- 每个播客节目在 RSS 中是一个 `<item>`
- 音频 URL 在 `<enclosure url="...">` 标签中
- feedparser 自动处理各种 XML 编码问题

示例：

```xml
<item>
  <title>E39 孟岩对话重轻</title>
  <enclosure url="https://example.com/audio.m4a" type="audio/x-m4a"/>
  <pubDate>Fri, 06 Dec 2024 08:00:00 +0000</pubDate>
</item>
```

### OPML 格式

OPML (Outline Processor Markup Language) 用于导出/导入订阅列表。

- `xmlUrl` 属性包含 RSS 地址
- 可以从小宇宙等播客 App 导出

示例：

```xml
<outline text="无人知晓" type="rss" xmlUrl="https://example.com/rss"/>
```

## 异步下载

使用 `httpx + asyncio` 实现异步并发下载：

- **异步 IO**: 同时发起多个 HTTP 请求，不阻塞等待
- **断点续传**: 通过 HTTP Range header，下载中断后可从断点继续
- 播客音频一般是 MP3/M4A 格式，单集几十到几百 MB

## GPU 优化配置

### RTX 4090 推荐配置

```python
# transcriber.py
batch_size = 32          # VRAM 充足可设置大值
compute_type = "float16" # 平衡精度和速度
device = "cuda"
```

### 显存占用参考

| 模型 | 显存占用 | 速度 (相对) |
|------|---------|-----------|
| tiny | ~1GB | 10x |
| base | ~1.5GB | 7x |
| small | ~2GB | 4x |
| medium | ~5GB | 2x |
| large-v3 | ~10GB | 1x (最准) |

## 依赖版本锁定的重要性

详见 [method.md](../method.md) 的"为什么这么复杂"章节。

核心问题：

1. **cuDNN 9 vs 8 冲突**
2. **PyTorch 2.6 破坏性变更**
3. **transformers 安全检查**
4. **模型格式兼容性**

这就是为什么我们：

- 锁定 PyTorch 2.5.1
- 使用 safetensors 格式模型
- 手动设置 LD_LIBRARY_PATH
