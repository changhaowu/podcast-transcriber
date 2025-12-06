播客批量转文字技巧：小宇宙，喜马拉雅都能用！
作者： 森山一墨

0. 前言
由于部分播客存在一期节目时间过长（1.5h 及以上）的问题，对我而言少有这么长的完全放空时间。如何减轻收听的时间成本？

最高效的办法莫过于就是将音频批量转换为文本。

1. 两个好用的转文字工具
1.1 视频转文字助手（付费/专业版）
这一点“视频转文字助手”就做的很好。软件除了视频转文字、翻译功能之外，其内置的录音转文字功能更是一个效率法宝。不仅支持上传多种不同格式的音频文件，还能批量导入并实现转换，在转换速度上根本没得挑。

详细操作步骤：

打开软件，在首页找到“录音转文字”功能。

将所需转换的音频批量导入到软件中。

在下方根据需求设置输出格式、识别语种、使用场景。

点击“开始转换”，稍等片刻即可获取文本。

优点： 音频识别表现优异，语言类型丰富（支持日语、英语、维吾尔语、闽南语等）。

1.2 飞书妙记（免费/个人版）
飞书妙记提供了免费的视频/音频转文字功能，含时间戳、自动区分并标记说话人、提取关键词，简直是神兵利器。

⚠️ 空间容量注意：

企业认证用户： 免费空间 10G。

个人版（未认证）： 免费空间仅 2G（该方案从 2023 年 4 月 3 日起正式执行）。

参考资料：

思路来源：B 站 up 主 [风尘噗噗啊]

相关文章：《年度征文 | 节时提效，用飞书妙记提升学习体验》、《求职遭遇全英文面试，我靠这些方法度过难关》

关于妙记的使用不再赘述，几乎是开箱即用。当前的核心问题转化为：如何获取播客的音频文件？

2. 音频下载方案一：喜马拉雅
喜马拉雅平台的所有免费播客可以通过“油猴脚本”批量下载，并支持自动命名。

核心工具：喜马拉雅专辑下载器（油猴脚本）
操作步骤：

安装油猴插件（Tampermonkey）及“喜马拉雅专辑下载器”脚本（初次使用者请自行搜索 B 站教程）。

打开喜马拉雅网页版，搜索想下载的播客（例如《组织进化论》）。

页面会出现下载器面板，点击“加载数据”，即可下载当前页面的所有内容。

注意： 它是按页下载的，如果节目较多（如 E40-E12 在第一页，E11-E1 在第二页），需要翻页分次下载。

⚠️ 注意事项：

下载时请勿跳转到其他页面，否则下载会停止。

喜马拉雅限制：每天只能下载 600M。

若无法加载下载器，可在脚本设置中选择“重置到出厂”。

3. 音频下载方案二：小宇宙 & 其他平台
如果播客只能在小宇宙收听，或者你想下载其他平台的播客，最好的办法是：获取 RSS 订阅源 + MusicBee 软件下载。

第一步：获取 RSS 订阅源（三种方法）
方法 A：利用统计网站查询（推荐） 直接在播客统计网站 中文播客榜 (xyzrank.com) 使用 Ctrl+F 查询播客名称。类似 WiFi 的标志就是 RSS 地址。该网站收录了 1600+ 个订阅数大于 500 的播客。

方法 B：小宇宙 App 导出 OPML（最稳妥）

在小宇宙 App “我的订阅”右上角点击“分享”按钮。

选择“导出 OPML”，勾选需要转文字的播客，导出文件。

在电脑上用记事本打开该 .opml 文件。

找到 xmlUrl="..."，引号里的地址就是 RSS 订阅源。

方法 C：RSSHub Radar 生成（仅抓取近期）

分享播客链接并在浏览器打开。

使用 RSSHub Radar 插件自动生成订阅源。

缺点： 此方法生成的 RSS 往往不能抓取往期所有音频，只能抓取网页加载出来的部分。

第二步：使用 MusicBee 抓取音频
工具： MusicBee 播放器 教程： 参考 B 站 up 主 [食品级柠檬酸] 的视频《如何用一个软件下载播客所有音频》。

利用 MusicBee 的 RSS 订阅功能，填入上一步获取的 RSS 地址，即可批量下载并自动按节目名称命名。

4. 总结
通过以上介绍的方法，下载的文件都会按照音频对应的节目名称命名，大大省去了后续重命名的时间。

只要是能够嗅探音频的插件，其实都能实现下载效果，甚至可以手动打开浏览器的开发者工具（F12）来获取音频链接，但文件命名方面可能会比较麻烦。

最后提醒： 并不是所有音频都适合转文字。播客的乐趣在于“听”，转文字只是为了方便摘录观点或者快速筛选本期播客是否值得全部听。若时间充裕，不妨听一听。

---

# 本地 WhisperX 转录方案

> 2024-12 更新：使用本地 GPU 运行 WhisperX 进行高质量转录

## 为什么要本地部署？

- **隐私**：音频不上传到云端
- **成本**：一次部署，无限使用（飞书妙记有容量限制）
- **质量**：large-v3 模型识别效果极佳，尤其中文
- **速度**：RTX 4090 转录 1 小时音频仅需 1-2 分钟

## 理想中的工作流（看起来很简单）

```bash
# 1. 安装依赖
pip install whisperx

# 2. 转录
whisperx audio.m4a --model large-v3 --language zh
```

就这么简单？**大错特错。**

---

## 现实中的兼容性地狱

### 依赖链条分析

WhisperX 的依赖链极其复杂：

```
WhisperX
├── faster-whisper (语音识别后端)
│   └── ctranslate2 (推理引擎)
│       └── cuDNN 9 (NVIDIA 深度学习库)
├── pyannote-audio (说话人区分)
│   └── PyTorch
│       └── cuDNN 8 (PyTorch 预编译版本)
├── transformers (模型加载)
│   └── safetensors (安全模型格式)
└── wav2vec2 (时间戳对齐)
```

**核心矛盾**：ctranslate2 需要 cuDNN 9，但 PyTorch 预编译包带的是 cuDNN 8。

### 我们遇到的问题清单

#### 问题 1：cuDNN 版本冲突

**现象**：
```
OSError: libcudnn.so.9: cannot open shared object file
```

**原因**：
- ctranslate2 >= 4.5 强制要求 cuDNN 9
- PyTorch 2.x 预编译包内置 cuDNN 8
- 系统默认 LD_LIBRARY_PATH 找不到 cuDNN 9

**解决方案**：
```python
# config.py 中自动设置路径
def setup_cudnn_path():
    import nvidia.cublas.lib
    import nvidia.cudnn.lib
    cublas_path = os.path.dirname(nvidia.cublas.lib.__file__)
    cudnn_path = os.path.dirname(nvidia.cudnn.lib.__file__)
    os.environ["LD_LIBRARY_PATH"] = f"{cublas_path}:{cudnn_path}:{os.environ.get('LD_LIBRARY_PATH', '')}"
```

或在 shell 中：
```bash
export LD_LIBRARY_PATH=$(python3 -c 'import nvidia.cudnn.lib; print(nvidia.cudnn.lib.__path__[0])'):$LD_LIBRARY_PATH
```

#### 问题 2：PyTorch 2.6 weights_only 破坏性变更

**现象**：
```
_pickle.UnpicklingError: Weights only load failed...
```

**原因**：
- PyTorch 2.6 将 `torch.load()` 的 `weights_only` 默认值从 `False` 改为 `True`
- pyannote-audio 的模型文件不兼容这个新默认值

**解决方案**：
```bash
# 降级到 PyTorch 2.5.1
pip install torch==2.5.1+cu121 torchaudio==2.5.1+cu121 --index-url https://download.pytorch.org/whl/cu121
```

#### 问题 3：transformers CVE 安全检查

**现象**：
```
ValueError: The model contains unsafe code... use trust_remote_code=True
```

**原因**：
- transformers 库检测到 wav2vec2 模型使用了 pickle 格式（有安全风险）
- 默认拒绝加载非 safetensors 格式的模型

**解决方案**：
```python
# transcriber.py 中使用 safetensors 格式的模型
ALIGN_MODELS_SAFETENSORS = {
    "zh": "wbbbbb/wav2vec2-large-chinese-zh-cn",  # 这个仓库有 safetensors
}
```

#### 问题 4：wav2vec2 模型缓存不完整

**现象**：
- 卡在 `[3/4] 时间戳对齐...` 阶段
- 模型目录存在但缺少 `model.safetensors`

**解决方案**：
```python
# 手动下载模型
from huggingface_hub import snapshot_download
snapshot_download("wbbbbb/wav2vec2-large-chinese-zh-cn")
```

### 最终可用的依赖组合

```
# requirements.txt (2024-12 测试通过)
torch==2.5.1+cu121
torchaudio==2.5.1+cu121
whisperx @ git+https://github.com/m-bain/whisperx.git
faster-whisper>=1.0.0
ctranslate2>=4.5.0
pyannote-audio>=3.1
nvidia-cudnn-cu12>=9.0
nvidia-cublas-cu12
```

### 关键配置文件

**run.sh** - 启动脚本：
```bash
#!/bin/bash
cd "$(dirname "$0")"
source .venv/bin/activate

# 关键：设置 cuDNN 9 库路径
export LD_LIBRARY_PATH=$(python3 -c '
import nvidia.cublas.lib, nvidia.cudnn.lib, os
print(os.path.dirname(nvidia.cublas.lib.__file__) + ":" + os.path.dirname(nvidia.cudnn.lib.__file__))
'):$LD_LIBRARY_PATH

python main.py "$@"
```

---

## 为什么这么复杂？

### 1. Python ML 生态的碎片化

每个库都有自己的 CUDA/cuDNN 版本偏好：
- PyTorch 官方预编译包绑定特定 CUDA 版本
- ctranslate2 追求最新 cuDNN 特性
- 两者的发布周期不同步

### 2. 隐式依赖太多

`pip install whisperx` 看起来是一条命令，实际拉取了：
- 50+ 个 Python 包
- 多个 NVIDIA 运行时库
- 数 GB 的预训练模型

任何一环版本不对，整个链条就断了。

### 3. 破坏性变更频繁

- PyTorch 2.6 改变 weights_only 默认值
- transformers 增加安全检查
- ctranslate2 升级 cuDNN 要求

这些变更各自合理，但组合起来就是灾难。

### 4. 错误信息不直观

```
libcudnn.so.9: cannot open shared object file
```

这条错误完全没提到是 ctranslate2 需要它，也没说 PyTorch 带的是 cuDNN 8。需要深入理解整个依赖链才能定位。

---

## 经验教训

1. **锁定版本**：用 `pip freeze > requirements.txt` 记录可用的版本组合
2. **使用虚拟环境**：避免系统 Python 污染
3. **理解依赖链**：出问题时能快速定位是哪一环
4. **保持耐心**：ML 工具链的兼容性问题是常态，不是例外

---

## 使用方法

```bash
# 转录单个文件
./run.sh main --audio audio.m4a --model large-v3 --format plain

# 从 RSS 下载并转录
./run.sh main --rss "https://..." --episodes 1

# 关闭说话人区分（更快）
./run.sh main --audio audio.m4a --no-diarization
```

输出位置：`output/transcripts/`