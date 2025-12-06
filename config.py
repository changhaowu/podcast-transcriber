"""
配置文件

包含默认设置和环境变量读取
"""

import os
import sys
from pathlib import Path
from typing import Optional


def setup_cudnn_path():
    """
    自动设置 cuDNN 9 库路径

    ctranslate2 >= 4.5 需要 cuDNN 9，但 PyTorch 预编译包的路径可能不在 LD_LIBRARY_PATH 中。
    此函数自动检测并添加正确的库路径。
    """
    try:
        import nvidia.cublas.lib
        import nvidia.cudnn.lib

        cublas_path = os.path.dirname(nvidia.cublas.lib.__file__)
        cudnn_path = os.path.dirname(nvidia.cudnn.lib.__file__)

        current_ld_path = os.environ.get("LD_LIBRARY_PATH", "")
        new_paths = f"{cublas_path}:{cudnn_path}"

        if cublas_path not in current_ld_path:
            os.environ["LD_LIBRARY_PATH"] = f"{new_paths}:{current_ld_path}"
    except ImportError:
        pass  # nvidia 包未安装，跳过


# 自动配置 CUDA 环境
setup_cudnn_path()

# ============ 路径配置 ============

# 项目根目录
PROJECT_ROOT = Path(__file__).parent

# 默认输出目录
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "output"
DEFAULT_AUDIO_DIR = DEFAULT_OUTPUT_DIR / "audio"
DEFAULT_TRANSCRIPT_DIR = DEFAULT_OUTPUT_DIR / "transcripts"


# ============ Whisper配置 ============

# 模型大小: tiny, base, small, medium, large-v3
WHISPER_MODEL_SIZE = os.environ.get("WHISPER_MODEL_SIZE", "large-v3")

# 计算设备: cuda, cpu
WHISPER_DEVICE = os.environ.get("WHISPER_DEVICE", "cuda")

# 计算精度: float16, int8, float32
WHISPER_COMPUTE_TYPE = os.environ.get("WHISPER_COMPUTE_TYPE", "float16")

# 批处理大小 (根据GPU显存调整，4090可用32)
WHISPER_BATCH_SIZE = int(os.environ.get("WHISPER_BATCH_SIZE", "16"))

# 默认语言 (None=自动检测, zh=中文, en=英文)
DEFAULT_LANGUAGE: Optional[str] = os.environ.get("DEFAULT_LANGUAGE", "zh")


# ============ HuggingFace配置 ============

# HuggingFace Token (说话人区分需要)
# 获取方式: https://huggingface.co/settings/tokens
HF_TOKEN: Optional[str] = os.environ.get("HF_TOKEN")


# ============ 下载配置 ============

# 最大并发下载数
MAX_DOWNLOAD_CONCURRENT = int(os.environ.get("MAX_DOWNLOAD_CONCURRENT", "4"))

# 下载超时时间(秒)
DOWNLOAD_TIMEOUT = float(os.environ.get("DOWNLOAD_TIMEOUT", "300"))


# ============ 输出配置 ============

# 默认输出格式: plain, timestamp, srt, json
DEFAULT_FORMAT = os.environ.get("DEFAULT_FORMAT", "plain")

# 是否合并连续同一说话人的片段
MERGE_SPEAKERS = os.environ.get("MERGE_SPEAKERS", "true").lower() == "true"


# ============ 辅助函数 ============

def ensure_dirs():
    """确保必要的目录存在"""
    DEFAULT_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    DEFAULT_TRANSCRIPT_DIR.mkdir(parents=True, exist_ok=True)


def print_config():
    """打印当前配置"""
    print("=== 当前配置 ===")
    print(f"Whisper模型: {WHISPER_MODEL_SIZE}")
    print(f"计算设备: {WHISPER_DEVICE}")
    print(f"计算精度: {WHISPER_COMPUTE_TYPE}")
    print(f"批处理大小: {WHISPER_BATCH_SIZE}")
    print(f"默认语言: {DEFAULT_LANGUAGE or '自动检测'}")
    print(f"HuggingFace Token: {'已设置' if HF_TOKEN else '未设置'}")
    print(f"并发下载数: {MAX_DOWNLOAD_CONCURRENT}")
    print(f"输出格式: {DEFAULT_FORMAT}")
    print()


if __name__ == "__main__":
    print_config()
