#!/usr/bin/env python3
"""
播客RSS到文字转录工具

用法:
    # 从RSS下载并转录
    python main.py --rss "https://..." --output ./output

    # 从OPML批量处理
    python main.py --opml podcasts.opml --output ./output

    # 只转录本地音频
    python main.py --audio ./audio_dir --output ./transcripts

    # 查看帮助
    python main.py --help
"""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

import config
from src.rss_parser import parse_rss, parse_opml
from src.downloader import download_episodes_sync
from src.transcriber import Transcriber
from src.formatter import save_transcript, get_extension, FormatType

app = typer.Typer(
    name="podcast-transcript",
    help="播客RSS到文字转录工具 - 支持说话人区分",
    add_completion=False,
)
console = Console()


@app.command()
def main(
    # 输入源 (三选一)
    rss: Optional[str] = typer.Option(
        None, "--rss", "-r",
        help="RSS订阅地址",
    ),
    opml: Optional[Path] = typer.Option(
        None, "--opml", "-o",
        help="OPML文件路径",
    ),
    audio: Optional[Path] = typer.Option(
        None, "--audio", "-a",
        help="本地音频文件或目录",
    ),

    # 输出配置
    output: Path = typer.Option(
        config.DEFAULT_OUTPUT_DIR,
        "--output", "-O",
        help="输出目录",
    ),
    format: str = typer.Option(
        config.DEFAULT_FORMAT,
        "--format", "-f",
        help="输出格式: plain|timestamp|srt|json",
    ),

    # 处理选项
    limit: Optional[int] = typer.Option(
        None, "--limit", "-l",
        help="只处理最新N期",
    ),
    model: str = typer.Option(
        config.WHISPER_MODEL_SIZE,
        "--model", "-m",
        help="Whisper模型: tiny|base|small|medium|large-v3",
    ),
    language: Optional[str] = typer.Option(
        config.DEFAULT_LANGUAGE,
        "--language", "-L",
        help="指定语言 (zh=中文, en=英文, None=自动检测)",
    ),
    no_diarization: bool = typer.Option(
        False, "--no-diarization",
        help="禁用说话人区分",
    ),
    batch_size: int = typer.Option(
        config.WHISPER_BATCH_SIZE,
        "--batch-size", "-b",
        help="批处理大小 (根据GPU显存调整)",
    ),

    # 其他
    skip_download: bool = typer.Option(
        False, "--skip-download",
        help="跳过下载，只转录已有音频",
    ),
    show_config: bool = typer.Option(
        False, "--show-config",
        help="显示当前配置",
    ),
):
    """
    播客RSS到文字转录工具

    支持从RSS订阅、OPML文件或本地音频进行转录，
    输出带说话人标签的文本。
    """
    # 显示配置
    if show_config:
        config.print_config()
        return

    # 验证输入
    input_count = sum([rss is not None, opml is not None, audio is not None])
    if input_count == 0:
        console.print("[red]错误: 请指定输入源 (--rss, --opml, 或 --audio)[/red]")
        raise typer.Exit(1)
    if input_count > 1:
        console.print("[red]错误: 只能指定一个输入源[/red]")
        raise typer.Exit(1)

    # 验证格式
    valid_formats = ["plain", "timestamp", "srt", "json"]
    if format not in valid_formats:
        console.print(f"[red]错误: 不支持的格式 '{format}'，可选: {valid_formats}[/red]")
        raise typer.Exit(1)

    # 创建输出目录
    output = Path(output)
    audio_dir = output / "audio"
    transcript_dir = output / "transcripts"
    audio_dir.mkdir(parents=True, exist_ok=True)
    transcript_dir.mkdir(parents=True, exist_ok=True)

    # 收集要处理的音频文件
    audio_files = []

    # 模式1: RSS订阅
    if rss:
        console.print(Panel(f"[bold]RSS模式[/bold]\n{rss}"))

        with console.status("解析RSS订阅..."):
            episodes = parse_rss(rss)
            console.print(f"找到 [green]{len(episodes)}[/green] 个节目")

        if limit:
            episodes = episodes[:limit]
            console.print(f"限制处理前 [yellow]{limit}[/yellow] 个")

        if not skip_download:
            console.print("\n[bold]下载音频...[/bold]")
            audio_files = download_episodes_sync(
                episodes,
                audio_dir,
                max_concurrent=config.MAX_DOWNLOAD_CONCURRENT,
            )
            console.print(f"成功下载 [green]{len(audio_files)}[/green] 个文件")
        else:
            # 使用已存在的文件
            for ep in episodes:
                for ext in [".mp3", ".m4a", ".wav"]:
                    path = audio_dir / f"{ep.safe_title}{ext}"
                    if path.exists():
                        audio_files.append(path)
                        break

    # 模式2: OPML文件
    elif opml:
        console.print(Panel(f"[bold]OPML模式[/bold]\n{opml}"))

        with console.status("解析OPML文件..."):
            subscriptions = parse_opml(str(opml))
            console.print(f"找到 [green]{len(subscriptions)}[/green] 个订阅")

        for sub in subscriptions:
            console.print(f"\n[bold]{sub['title']}[/bold]")
            try:
                episodes = parse_rss(sub["rss_url"])
                if limit:
                    episodes = episodes[:limit]

                if not skip_download:
                    files = download_episodes_sync(
                        episodes,
                        audio_dir / sub["title"][:50],
                        max_concurrent=config.MAX_DOWNLOAD_CONCURRENT,
                    )
                    audio_files.extend(files)
            except Exception as e:
                console.print(f"[red]处理失败: {e}[/red]")

    # 模式3: 本地音频
    elif audio:
        console.print(Panel(f"[bold]本地音频模式[/bold]\n{audio}"))

        audio_path = Path(audio)
        if audio_path.is_file():
            audio_files = [audio_path]
        elif audio_path.is_dir():
            audio_files = list(audio_path.glob("*.mp3"))
            audio_files += list(audio_path.glob("*.m4a"))
            audio_files += list(audio_path.glob("*.wav"))
            audio_files += list(audio_path.glob("*.flac"))
        else:
            console.print(f"[red]错误: 路径不存在 {audio}[/red]")
            raise typer.Exit(1)

        console.print(f"找到 [green]{len(audio_files)}[/green] 个音频文件")

    if not audio_files:
        console.print("[yellow]没有找到需要处理的音频文件[/yellow]")
        raise typer.Exit(0)

    # 初始化转录器
    console.print("\n[bold]初始化转录器...[/bold]")

    # 检查HF_TOKEN
    if not no_diarization and not config.HF_TOKEN:
        console.print("[yellow]警告: 未设置HF_TOKEN，将禁用说话人区分[/yellow]")
        console.print("设置方法: export HF_TOKEN=your_token")
        no_diarization = True

    transcriber = Transcriber(
        model_size=model,
        device=config.WHISPER_DEVICE,
        compute_type=config.WHISPER_COMPUTE_TYPE,
        batch_size=batch_size,
        hf_token=config.HF_TOKEN,
        language=language,
    )

    # 转录
    console.print(f"\n[bold]开始转录 ({len(audio_files)} 个文件)...[/bold]\n")

    success_count = 0
    for audio_path in audio_files:
        try:
            result = transcriber.transcribe(
                audio_path,
                diarize=not no_diarization,
            )

            # 保存结果
            ext = get_extension(format)
            output_name = audio_path.stem + ext
            output_path = transcript_dir / output_name

            save_transcript(
                result,
                output_path,
                format_type=format,
                merge_speakers=config.MERGE_SPEAKERS,
            )

            console.print(f"  [green]✓[/green] 保存: {output_path.name}")
            success_count += 1

        except Exception as e:
            console.print(f"  [red]✗[/red] 失败: {audio_path.name} - {e}")

    # 完成
    console.print(f"\n[bold green]完成！[/bold green]")
    console.print(f"成功转录: {success_count}/{len(audio_files)}")
    console.print(f"输出目录: {transcript_dir}")


@app.command("list")
def list_episodes(
    rss: str = typer.Argument(..., help="RSS订阅地址"),
    limit: int = typer.Option(10, "--limit", "-l", help="显示数量"),
):
    """列出RSS订阅中的节目"""
    with console.status("解析RSS订阅..."):
        episodes = parse_rss(rss)

    console.print(f"找到 [green]{len(episodes)}[/green] 个节目\n")

    for i, ep in enumerate(episodes[:limit], 1):
        duration = f" ({ep.duration // 60}分钟)" if ep.duration else ""
        date = ep.published.strftime("%Y-%m-%d") if ep.published else ""
        console.print(f"[bold]{i}.[/bold] {ep.title}")
        console.print(f"   [dim]{date}{duration}[/dim]")


@app.command("config")
def show_config():
    """显示当前配置"""
    config.print_config()

    console.print("[bold]环境变量说明:[/bold]")
    console.print("  HF_TOKEN          - HuggingFace token (说话人区分需要)")
    console.print("  WHISPER_MODEL_SIZE - 模型大小 (默认: large-v3)")
    console.print("  WHISPER_DEVICE    - 计算设备 (默认: cuda)")
    console.print("  WHISPER_BATCH_SIZE - 批处理大小 (默认: 16)")
    console.print("  DEFAULT_LANGUAGE  - 默认语言 (默认: zh)")


if __name__ == "__main__":
    app()
