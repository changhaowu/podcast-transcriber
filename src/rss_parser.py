"""
RSS/OPML解析模块

功能:
- 解析RSS订阅源，提取播客节目列表
- 解析OPML文件，提取多个RSS订阅地址
"""

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from xml.etree import ElementTree

import feedparser


@dataclass
class Episode:
    """播客单集信息"""
    title: str
    audio_url: str
    published: Optional[datetime] = None
    duration: Optional[int] = None  # 秒
    description: Optional[str] = None
    guid: Optional[str] = None

    def __post_init__(self):
        # 清理标题中的非法文件名字符
        self.safe_title = re.sub(r'[<>:"/\\|?*]', '_', self.title)
        self.safe_title = self.safe_title.strip()[:200]  # 限制长度


def parse_rss(url: str) -> list[Episode]:
    """
    解析RSS订阅源

    Args:
        url: RSS订阅地址

    Returns:
        Episode列表，按发布时间降序(最新在前)
    """
    feed = feedparser.parse(url)

    if feed.bozo and not feed.entries:
        raise ValueError(f"无法解析RSS: {feed.bozo_exception}")

    episodes = []

    for entry in feed.entries:
        # 提取音频URL (enclosure标签)
        audio_url = None
        for link in entry.get("links", []):
            if link.get("rel") == "enclosure" or link.get("type", "").startswith("audio"):
                audio_url = link.get("href")
                break

        # 备选: enclosures属性
        if not audio_url and hasattr(entry, "enclosures") and entry.enclosures:
            audio_url = entry.enclosures[0].get("href")

        if not audio_url:
            continue  # 跳过没有音频的条目

        # 解析发布时间
        published = None
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            try:
                published = datetime(*entry.published_parsed[:6])
            except (TypeError, ValueError):
                pass

        # 解析时长
        duration = None
        itunes_duration = entry.get("itunes_duration")
        if itunes_duration:
            duration = _parse_duration(itunes_duration)

        episode = Episode(
            title=entry.get("title", "未知标题"),
            audio_url=audio_url,
            published=published,
            duration=duration,
            description=entry.get("summary"),
            guid=entry.get("id"),
        )
        episodes.append(episode)

    # 按发布时间降序排序
    episodes.sort(key=lambda e: e.published or datetime.min, reverse=True)

    return episodes


def parse_opml(file_path: str) -> list[dict]:
    """
    解析OPML文件，提取订阅列表

    Args:
        file_path: OPML文件路径

    Returns:
        包含 {title, rss_url} 的字典列表
    """
    tree = ElementTree.parse(file_path)
    root = tree.getroot()

    subscriptions = []

    # OPML结构: opml > body > outline
    for outline in root.iter("outline"):
        xml_url = outline.get("xmlUrl")
        if xml_url:
            subscriptions.append({
                "title": outline.get("title") or outline.get("text") or "未知播客",
                "rss_url": xml_url,
            })

    return subscriptions


def _parse_duration(duration_str: str) -> Optional[int]:
    """
    解析iTunes时长格式

    支持格式:
    - "3600" (秒)
    - "01:00:00" (时:分:秒)
    - "60:00" (分:秒)
    """
    if not duration_str:
        return None

    duration_str = duration_str.strip()

    # 纯数字 = 秒
    if duration_str.isdigit():
        return int(duration_str)

    # 时:分:秒 或 分:秒
    parts = duration_str.split(":")
    try:
        if len(parts) == 3:
            h, m, s = map(int, parts)
            return h * 3600 + m * 60 + s
        elif len(parts) == 2:
            m, s = map(int, parts)
            return m * 60 + s
    except ValueError:
        pass

    return None


# 测试
if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        url = sys.argv[1]
        print(f"解析RSS: {url}")
        episodes = parse_rss(url)
        print(f"找到 {len(episodes)} 个节目:\n")
        for i, ep in enumerate(episodes[:5], 1):
            print(f"{i}. {ep.title}")
            print(f"   URL: {ep.audio_url[:80]}...")
            print(f"   发布: {ep.published}")
            print()
    else:
        print("用法: python rss_parser.py <RSS_URL>")
