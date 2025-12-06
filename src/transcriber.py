"""
WhisperX转录模块

功能:
- 语音转文字 (基于faster-whisper)
- 说话人区分 (基于pyannote-audio)
- 词级别时间戳对齐
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import torch

# 使用有 safetensors 格式的 wav2vec2 模型，避免 transformers CVE 检查
ALIGN_MODELS_SAFETENSORS = {
    "zh": "wbbbbb/wav2vec2-large-chinese-zh-cn",
}


@dataclass
class Segment:
    """单个语音片段"""
    start: float  # 开始时间(秒)
    end: float    # 结束时间(秒)
    text: str     # 文本内容
    speaker: Optional[str] = None  # 说话人标签


@dataclass
class TranscriptResult:
    """转录结果"""
    audio_path: str
    language: str
    segments: list[Segment] = field(default_factory=list)

    @property
    def full_text(self) -> str:
        """获取完整文本(不含说话人标签)"""
        return " ".join(seg.text for seg in self.segments)

    @property
    def speakers(self) -> set[str]:
        """获取所有说话人"""
        return {seg.speaker for seg in self.segments if seg.speaker}


class Transcriber:
    """
    WhisperX转录器

    工作流程:
    1. 加载音频
    2. Whisper语音识别
    3. wav2vec2时间戳对齐
    4. pyannote说话人区分
    5. 合并结果
    """

    def __init__(
        self,
        model_size: str = "large-v3",
        device: str = "cuda",
        compute_type: str = "float16",
        batch_size: int = 16,
        hf_token: Optional[str] = None,
        language: Optional[str] = None,
    ):
        """
        初始化转录器

        Args:
            model_size: Whisper模型大小 (tiny/base/small/medium/large-v3)
            device: 设备 (cuda/cpu)
            compute_type: 计算精度 (float16/int8/float32)
            batch_size: 批处理大小 (GPU显存足够可调大)
            hf_token: HuggingFace token (说话人区分需要)
            language: 指定语言 (None=自动检测, zh=中文)
        """
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self.batch_size = batch_size
        self.hf_token = hf_token or os.environ.get("HF_TOKEN")
        self.language = language

        self._model = None
        self._diarize_model = None

        # 检查GPU
        if device == "cuda" and not torch.cuda.is_available():
            print("警告: CUDA不可用，切换到CPU模式")
            self.device = "cpu"
            self.compute_type = "int8"

    def _load_model(self):
        """延迟加载Whisper模型"""
        if self._model is None:
            import whisperx

            print(f"加载Whisper模型: {self.model_size} ({self.device}, {self.compute_type})", flush=True)
            self._model = whisperx.load_model(
                self.model_size,
                self.device,
                compute_type=self.compute_type,
            )
            print("模型加载完成", flush=True)
        return self._model

    def _load_diarize_model(self):
        """延迟加载说话人区分模型"""
        if self._diarize_model is None:
            import whisperx

            if not self.hf_token:
                print("警告: 未设置HF_TOKEN，跳过说话人区分")
                return None

            print("加载说话人区分模型...")
            self._diarize_model = whisperx.DiarizationPipeline(
                use_auth_token=self.hf_token,
                device=self.device,
            )
        return self._diarize_model

    def transcribe(
        self,
        audio_path: str | Path,
        diarize: bool = True,
        min_speakers: Optional[int] = None,
        max_speakers: Optional[int] = None,
    ) -> TranscriptResult:
        """
        转录音频文件

        Args:
            audio_path: 音频文件路径
            diarize: 是否进行说话人区分
            min_speakers: 最少说话人数
            max_speakers: 最多说话人数

        Returns:
            TranscriptResult 转录结果
        """
        import whisperx

        audio_path = str(audio_path)
        print(f"\n转录: {Path(audio_path).name}", flush=True)

        # 1. 加载音频
        print("  [1/4] 加载音频...", flush=True)
        audio = whisperx.load_audio(audio_path)

        # 2. Whisper转录
        model = self._load_model()
        print("  [2/4] 语音识别...", flush=True)
        result = model.transcribe(
            audio,
            batch_size=self.batch_size,
            language=self.language,
        )
        detected_language = result.get("language", self.language or "unknown")
        print(f"       检测语言: {detected_language}", flush=True)

        # 3. 时间戳对齐
        print("  [3/4] 时间戳对齐...", flush=True)
        # 优先使用有 safetensors 的模型，避免 transformers CVE 检查
        align_model_name = ALIGN_MODELS_SAFETENSORS.get(detected_language)
        model_a, metadata = whisperx.load_align_model(
            language_code=detected_language,
            device=self.device,
            model_name=align_model_name,
        )
        result = whisperx.align(
            result["segments"],
            model_a,
            metadata,
            audio,
            self.device,
            return_char_alignments=False,
        )

        # 4. 说话人区分
        if diarize and self.hf_token:
            print("  [4/4] 说话人区分...", flush=True)
            diarize_model = self._load_diarize_model()
            if diarize_model:
                diarize_segments = diarize_model(
                    audio,
                    min_speakers=min_speakers,
                    max_speakers=max_speakers,
                )
                result = whisperx.assign_word_speakers(diarize_segments, result)
        else:
            print("  [4/4] 跳过说话人区分", flush=True)

        # 构建结果
        segments = []
        for seg in result.get("segments", []):
            segment = Segment(
                start=seg.get("start", 0),
                end=seg.get("end", 0),
                text=seg.get("text", "").strip(),
                speaker=seg.get("speaker"),
            )
            if segment.text:  # 跳过空片段
                segments.append(segment)

        return TranscriptResult(
            audio_path=audio_path,
            language=detected_language,
            segments=segments,
        )

    def transcribe_batch(
        self,
        audio_paths: list[str | Path],
        diarize: bool = True,
        **kwargs,
    ) -> list[TranscriptResult]:
        """
        批量转录多个音频文件

        Args:
            audio_paths: 音频文件路径列表
            diarize: 是否进行说话人区分
            **kwargs: 传递给transcribe的其他参数

        Returns:
            TranscriptResult列表
        """
        results = []
        total = len(audio_paths)

        for i, path in enumerate(audio_paths, 1):
            print(f"\n[{i}/{total}] ", end="")
            try:
                result = self.transcribe(path, diarize=diarize, **kwargs)
                results.append(result)
            except Exception as e:
                print(f"转录失败: {path} - {e}")
                continue

        return results


# 测试
if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        audio_path = sys.argv[1]
        hf_token = os.environ.get("HF_TOKEN")

        if not hf_token:
            print("警告: 未设置HF_TOKEN环境变量，将跳过说话人区分")
            print("设置方法: export HF_TOKEN=your_token")

        transcriber = Transcriber(
            model_size="large-v3",
            device="cuda",
            batch_size=16,
            hf_token=hf_token,
            language="zh",
        )

        result = transcriber.transcribe(audio_path)

        print(f"\n=== 转录结果 ===")
        print(f"语言: {result.language}")
        print(f"说话人: {result.speakers}")
        print(f"片段数: {len(result.segments)}")
        print("\n前5个片段:")
        for seg in result.segments[:5]:
            speaker = f"[{seg.speaker}]" if seg.speaker else ""
            print(f"  [{seg.start:.1f}s-{seg.end:.1f}s] {speaker} {seg.text}")
    else:
        print("用法: python -m src.transcriber <AUDIO_FILE>")
        print("环境变量: HF_TOKEN (HuggingFace token)")
