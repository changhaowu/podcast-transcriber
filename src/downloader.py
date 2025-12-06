"""
异步音频下载模块

功能:
- 并发下载多个音频文件
- 支持断点续传
- 进度条显示
"""

import asyncio
from pathlib import Path
from typing import Optional

import httpx
from tqdm.asyncio import tqdm

from .rss_parser import Episode


async def download_episode(
    client: httpx.AsyncClient,
    episode: Episode,
    output_dir: Path,
    progress_bar: Optional[tqdm] = None,
) -> Optional[Path]:
    """
    下载单个播客节目

    Args:
        client: httpx异步客户端
        episode: 节目信息
        output_dir: 输出目录
        progress_bar: 可选的进度条

    Returns:
        下载文件路径，失败返回None
    """
    # 确定文件扩展名
    url = episode.audio_url
    if ".mp3" in url.lower():
        ext = ".mp3"
    elif ".m4a" in url.lower():
        ext = ".m4a"
    elif ".wav" in url.lower():
        ext = ".wav"
    else:
        ext = ".mp3"  # 默认

    filename = f"{episode.safe_title}{ext}"
    output_path = output_dir / filename

    # 检查是否已下载
    if output_path.exists():
        file_size = output_path.stat().st_size
        if file_size > 1024 * 1024:  # > 1MB 认为已完成
            if progress_bar:
                progress_bar.update(1)
            return output_path

    try:
        # 尝试获取文件大小(用于断点续传)
        existing_size = 0
        if output_path.exists():
            existing_size = output_path.stat().st_size

        headers = {}
        if existing_size > 0:
            headers["Range"] = f"bytes={existing_size}-"

        async with client.stream("GET", url, headers=headers, follow_redirects=True) as response:
            if response.status_code == 416:  # Range not satisfiable = 已完成
                if progress_bar:
                    progress_bar.update(1)
                return output_path

            response.raise_for_status()

            # 确定写入模式
            mode = "ab" if existing_size > 0 and response.status_code == 206 else "wb"

            with open(output_path, mode) as f:
                async for chunk in response.aiter_bytes(chunk_size=8192):
                    f.write(chunk)

        if progress_bar:
            progress_bar.update(1)

        return output_path

    except Exception as e:
        print(f"\n下载失败: {episode.title[:50]} - {e}")
        if progress_bar:
            progress_bar.update(1)
        return None


async def download_episodes(
    episodes: list[Episode],
    output_dir: str | Path,
    max_concurrent: int = 4,
    timeout: float = 300.0,
) -> list[Path]:
    """
    并发下载多个播客节目

    Args:
        episodes: 节目列表
        output_dir: 输出目录
        max_concurrent: 最大并发数
        timeout: 单个请求超时时间(秒)

    Returns:
        成功下载的文件路径列表
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 创建信号量控制并发
    semaphore = asyncio.Semaphore(max_concurrent)

    async def download_with_semaphore(client, episode, pbar):
        async with semaphore:
            return await download_episode(client, episode, output_dir, pbar)

    # 配置客户端
    limits = httpx.Limits(max_keepalive_connections=max_concurrent, max_connections=max_concurrent * 2)
    timeout_config = httpx.Timeout(timeout, connect=30.0)

    async with httpx.AsyncClient(limits=limits, timeout=timeout_config) as client:
        with tqdm(total=len(episodes), desc="下载音频", unit="集") as pbar:
            tasks = [download_with_semaphore(client, ep, pbar) for ep in episodes]
            results = await asyncio.gather(*tasks, return_exceptions=True)

    # 过滤成功下载的文件
    downloaded = []
    for result in results:
        if isinstance(result, Path) and result.exists():
            downloaded.append(result)

    return downloaded


def download_episodes_sync(
    episodes: list[Episode],
    output_dir: str | Path,
    max_concurrent: int = 4,
) -> list[Path]:
    """
    同步包装器，方便在非async上下文中调用

    Args:
        episodes: 节目列表
        output_dir: 输出目录
        max_concurrent: 最大并发数

    Returns:
        成功下载的文件路径列表
    """
    return asyncio.run(download_episodes(episodes, output_dir, max_concurrent))


# 测试
if __name__ == "__main__":
    import sys

    from .rss_parser import parse_rss

    if len(sys.argv) > 1:
        url = sys.argv[1]
        output = sys.argv[2] if len(sys.argv) > 2 else "./output/audio"

        print(f"解析RSS: {url}")
        episodes = parse_rss(url)
        print(f"找到 {len(episodes)} 个节目")

        # 只下载前3个测试
        test_episodes = episodes[:3]
        print(f"\n测试下载前 {len(test_episodes)} 个...")

        downloaded = download_episodes_sync(test_episodes, output)
        print(f"\n成功下载 {len(downloaded)} 个文件:")
        for path in downloaded:
            print(f"  - {path}")
    else:
        print("用法: python -m src.downloader <RSS_URL> [OUTPUT_DIR]")
