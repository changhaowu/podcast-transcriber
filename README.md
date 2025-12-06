# 播客转录工具 (Podcast Transcriber)

基于 WhisperX 的本地播客转录工具，支持从 RSS/OPML 下载音频并自动转录为文字。

## ✨ 特性

- 🎯 **高质量转录**: 使用 OpenAI Whisper large-v3 模型，中文识别准确率极高
- ⚡ **GPU 加速**: RTX 4090 转录 1 小时音频仅需 1-2 分钟
- 🔒 **隐私保护**: 本地运行，音频不上传云端
- 📻 **RSS 支持**: 直接从 RSS/OPML 下载播客并转录
- 🎙️ **说话人区分**: 可选的说话人识别功能（pyannote-audio）
- 🕐 **时间戳对齐**: 精确的字级时间戳
- 📝 **多格式输出**: 支持纯文本、JSON、SRT、VTT 等格式

## 📋 系统要求

- **GPU**: NVIDIA GPU (推荐 8GB+ 显存)
- **CUDA**: CUDA 12.1+
- **Python**: 3.11+
- **系统**: Linux (Ubuntu/Debian 测试通过)
- **存储**: 至少 10GB 空闲空间（模型缓存）

## 🚀 快速开始

### 方式一：使用 uv（推荐，更快）

```bash
# 1. 安装 uv (如果还没安装)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 2. 克隆仓库
git clone https://github.com/changhaowu/podcast-transcriber.git
cd podcast-transcriber

# 3. 安装依赖（自动创建虚拟环境）
uv sync

# 4. 测试安装
./run.sh main --help
```

### 方式二：使用传统 pip

```bash
# 1. 克隆仓库
git clone https://github.com/YOUR_USERNAME/podcast-transcriber.git
cd podcast-transcriber

# 2. 创建虚拟环境
python3 -m venv .venv
source .venv/bin/activate

# 3. 安装 PyTorch 2.5.1 (不要用 2.6!)
pip install torch==2.5.1+cu121 torchaudio==2.5.1+cu121 --index-url https://download.pytorch.org/whl/cu121

# 4. 安装 CUDA 库
pip install nvidia-cudnn-cu12 nvidia-cublas-cu12

# 5. 安装其他依赖
pip install -r requirements.txt

# 6. 测试安装
./run.sh main --help
```

## 📖 使用方法

### 转录本地音频

```bash
./run.sh main --audio /path/to/audio.m4a --model large-v3 --format plain
```

### 从 RSS 下载并转录

```bash
./run.sh main --rss "https://example.com/podcast/rss" --episodes 1 --model large-v3
```

### 从 OPML 批量处理

```bash
./run.sh main --opml podcasts.opml --model large-v3
```

### 关闭说话人区分（更快）

```bash
./run.sh main --audio audio.m4a --no-diarization
```

### 指定输出格式

```bash
./run.sh main --audio audio.m4a --format json  # 或 srt, vtt
```

## 📁 输出位置

- **音频文件**: `output/audio/`
- **转录文本**: `output/transcripts/`

## ⚠️ 常见问题

### 为什么这么复杂？为什么不能直接 `pip install whisperx`？

详见 [method.md](method.md) 中的"兼容性地狱"章节。简而言之：

1. **cuDNN 版本冲突**: ctranslate2 需要 cuDNN 9，PyTorch 带的是 cuDNN 8
2. **PyTorch 2.6 破坏性变更**: weights_only 默认值改变，导致 pyannote 模型加载失败
3. **transformers 安全检查**: 拒绝加载非 safetensors 格式的模型
4. **模型缓存不完整**: 需手动下载 wav2vec2 模型

### 卡在 `[3/4] 时间戳对齐...` 怎么办？

手动下载 wav2vec2 模型：

```python
from huggingface_hub import snapshot_download
snapshot_download("wbbbbb/wav2vec2-large-chinese-zh-cn")
```

### 出现 `libcudnn.so.9: cannot open shared object file`？

检查 `run.sh` 是否正确设置了 `LD_LIBRARY_PATH`。

### 内存不足 (OOM) 怎么办？

1. 关闭说话人区分: `--no-diarization`
2. 使用更小的模型: `--model medium` 或 `base`
3. 减少 batch size (需要修改代码)

### 如何使用说话人区分功能？

说话人区分需要 HuggingFace 授权：

1. 注册 [HuggingFace](https://huggingface.co/) 账号
2. 接受模型使用协议：
   - [pyannote/segmentation-3.0](https://huggingface.co/pyannote/segmentation-3.0)
   - [pyannote/speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1)
3. 创建 [Access Token](https://huggingface.co/settings/tokens)
4. 设置环境变量：

```bash
export HF_TOKEN="your_token_here"
./run.sh main --audio audio.m4a
```

如果不需要说话人区分，使用 `--no-diarization` 跳过（更快）。

## 🛠️ 技术细节

### 依赖链条

```
WhisperX
├── faster-whisper (语音识别)
│   └── ctranslate2 (推理引擎)
│       └── cuDNN 9
├── pyannote-audio (说话人区分)
│   └── PyTorch 2.5.1
│       └── cuDNN 8
├── transformers (模型加载)
│   └── safetensors
└── wav2vec2 (时间戳对齐)
```

### 为什么使用 PyTorch 2.5.1？

PyTorch 2.6+ 将 `torch.load()` 的 `weights_only` 默认值改为 `True`，导致 pyannote-audio 无法加载模型。详见 [PyTorch 2.6 Release Notes](https://github.com/pytorch/pytorch/releases/tag/v2.6.0)。

### 更多技术细节

- [method.md](method.md) - 兼容性问题全解析（必读！）
- [docs/TECHNICAL.md](docs/TECHNICAL.md) - 架构设计和工作原理

## 📚 参考资料

- [WhisperX](https://github.com/m-bain/whisperx) - 带时间戳对齐的 Whisper
- [OpenAI Whisper](https://github.com/openai/whisper) - 原始 Whisper 模型
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) - 高效的 Whisper 实现
- [pyannote-audio](https://github.com/pyannote/pyannote-audio) - 说话人区分

## 📄 许可证

MIT License - 详见 [LICENSE](LICENSE)

## 🙏 致谢

- 感谢 [森山一墨](https://zhuanlan.zhihu.com/p/649371696) 提供的播客下载方法
- 感谢 OpenAI、SYSTRAN、pyannote 团队的开源贡献

## ⚡ 性能参考

测试环境: RTX 4090 24GB, CUDA 12.1, Ubuntu 22.04

| 音频时长 | 模型 | 说话人区分 | 转录时间 |
|---------|------|-----------|---------|
| 66 分钟 | large-v3 | 关闭 | ~1 分钟 |
| 112 分钟 | large-v3 | 关闭 | ~2 分钟 |

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

