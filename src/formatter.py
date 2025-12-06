"""
输出格式化模块

支持的格式:
- plain: 纯文本(带说话人标签)
- timestamp: 带时间戳的文本
- srt: SRT字幕格式
- json: JSON结构化数据
"""

import json
from pathlib import Path
from typing import Literal

from .transcriber import TranscriptResult, Segment

FormatType = Literal["plain", "timestamp", "srt", "json"]


def format_time_srt(seconds: float) -> str:
    """格式化时间为SRT格式 (HH:MM:SS,mmm)"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def format_time_simple(seconds: float) -> str:
    """格式化时间为简单格式 (HH:MM:SS 或 MM:SS)"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)

    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def _merge_consecutive_speakers(segments: list[Segment]) -> list[dict]:
    """
    合并连续同一说话人的片段

    将 [Speaker1: A, Speaker1: B, Speaker2: C]
    合并为 [Speaker1: A B, Speaker2: C]
    """
    if not segments:
        return []

    merged = []
    current = {
        "speaker": segments[0].speaker,
        "start": segments[0].start,
        "end": segments[0].end,
        "texts": [segments[0].text],
    }

    for seg in segments[1:]:
        if seg.speaker == current["speaker"]:
            # 同一说话人，合并
            current["end"] = seg.end
            current["texts"].append(seg.text)
        else:
            # 不同说话人，保存当前并开始新的
            merged.append({
                "speaker": current["speaker"],
                "start": current["start"],
                "end": current["end"],
                "text": " ".join(current["texts"]),
            })
            current = {
                "speaker": seg.speaker,
                "start": seg.start,
                "end": seg.end,
                "texts": [seg.text],
            }

    # 添加最后一个
    merged.append({
        "speaker": current["speaker"],
        "start": current["start"],
        "end": current["end"],
        "text": " ".join(current["texts"]),
    })

    return merged


def format_plain_text(result: TranscriptResult, merge_speakers: bool = True) -> str:
    """
    格式化为纯文本

    输出格式:
    Speaker 1: 大家好，欢迎收听本期节目。
    Speaker 2: 今天我们来聊一聊人工智能的话题。

    Args:
        result: 转录结果
        merge_speakers: 是否合并连续同一说话人的片段

    Returns:
        格式化的文本
    """
    lines = []

    if merge_speakers:
        merged = _merge_consecutive_speakers(result.segments)
        for item in merged:
            speaker = item["speaker"] or "Unknown"
            lines.append(f"{speaker}: {item['text']}")
    else:
        for seg in result.segments:
            speaker = seg.speaker or "Unknown"
            lines.append(f"{speaker}: {seg.text}")

    return "\n\n".join(lines)


def format_timestamped(result: TranscriptResult, merge_speakers: bool = True) -> str:
    """
    格式化为带时间戳的文本

    输出格式:
    [00:00:01] Speaker 1: 大家好，欢迎收听本期节目。
    [00:00:05] Speaker 2: 今天我们来聊一聊人工智能的话题。

    Args:
        result: 转录结果
        merge_speakers: 是否合并连续同一说话人的片段

    Returns:
        格式化的文本
    """
    lines = []

    if merge_speakers:
        merged = _merge_consecutive_speakers(result.segments)
        for item in merged:
            time_str = format_time_simple(item["start"])
            speaker = item["speaker"] or "Unknown"
            lines.append(f"[{time_str}] {speaker}: {item['text']}")
    else:
        for seg in result.segments:
            time_str = format_time_simple(seg.start)
            speaker = seg.speaker or "Unknown"
            lines.append(f"[{time_str}] {speaker}: {seg.text}")

    return "\n\n".join(lines)


def format_srt(result: TranscriptResult) -> str:
    """
    格式化为SRT字幕格式

    输出格式:
    1
    00:00:01,000 --> 00:00:04,500
    [Speaker 1] 大家好，欢迎收听本期节目。

    Args:
        result: 转录结果

    Returns:
        SRT格式字符串
    """
    lines = []

    for i, seg in enumerate(result.segments, 1):
        start_time = format_time_srt(seg.start)
        end_time = format_time_srt(seg.end)

        speaker_prefix = f"[{seg.speaker}] " if seg.speaker else ""

        lines.append(str(i))
        lines.append(f"{start_time} --> {end_time}")
        lines.append(f"{speaker_prefix}{seg.text}")
        lines.append("")  # 空行分隔

    return "\n".join(lines)


def format_json(result: TranscriptResult) -> str:
    """
    格式化为JSON结构化数据

    Args:
        result: 转录结果

    Returns:
        JSON字符串
    """
    data = {
        "audio_path": result.audio_path,
        "language": result.language,
        "speakers": list(result.speakers),
        "segments": [
            {
                "start": seg.start,
                "end": seg.end,
                "speaker": seg.speaker,
                "text": seg.text,
            }
            for seg in result.segments
        ],
        "full_text": result.full_text,
    }

    return json.dumps(data, ensure_ascii=False, indent=2)


def format_result(
    result: TranscriptResult,
    format_type: FormatType = "plain",
    merge_speakers: bool = True,
) -> str:
    """
    根据指定格式输出转录结果

    Args:
        result: 转录结果
        format_type: 输出格式 (plain/timestamp/srt/json)
        merge_speakers: 是否合并连续同一说话人的片段

    Returns:
        格式化的字符串
    """
    if format_type == "plain":
        return format_plain_text(result, merge_speakers)
    elif format_type == "timestamp":
        return format_timestamped(result, merge_speakers)
    elif format_type == "srt":
        return format_srt(result)
    elif format_type == "json":
        return format_json(result)
    else:
        raise ValueError(f"不支持的格式: {format_type}")


def save_transcript(
    result: TranscriptResult,
    output_path: str | Path,
    format_type: FormatType = "plain",
    merge_speakers: bool = True,
) -> Path:
    """
    保存转录结果到文件

    Args:
        result: 转录结果
        output_path: 输出文件路径
        format_type: 输出格式
        merge_speakers: 是否合并连续同一说话人的片段

    Returns:
        保存的文件路径
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    content = format_result(result, format_type, merge_speakers)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)

    return output_path


def get_extension(format_type: FormatType) -> str:
    """获取格式对应的文件扩展名"""
    extensions = {
        "plain": ".txt",
        "timestamp": ".txt",
        "srt": ".srt",
        "json": ".json",
    }
    return extensions.get(format_type, ".txt")
