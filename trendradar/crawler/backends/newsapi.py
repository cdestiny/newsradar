# coding=utf-8
"""
NewsAPI.org 数据后端

替代默认的 NewsNow API 后端，用于获取全球英文新闻热榜。
需要 NEWSAPI_API_KEY 环境变量或 config 配置。

文档: https://newsapi.org/docs/endpoints/top-headlines

支持的源类型:
  - top-headlines: 每个来源/国家/类别的头条新闻
  - everything: 按关键词搜索所有新闻（不产生热榜排名数据，trendradar 中不推荐）
"""
import json
import os
import random
import time
from typing import Dict, List, Optional, Tuple, Union

import requests


class NewsAPIBackend:
    """NewsAPI.org 数据后端"""

    API_BASE = "https://newsapi.org/v2"

    # 预定义的新闻源 -> 类别映射
    # 每个源都是独立的平台，像 NewsNow 的 toutiao/weibo 一样
    COUNTRY_SOURCES = {
        # 马来西亚
        "my-top": {
            "name": "Malaysia Top Headlines",
            "country": "my",
            "category": "general",
        },
        "my-business": {
            "name": "Malaysia Business",
            "country": "my",
            "category": "business",
        },
        "my-tech": {
            "name": "Malaysia Tech",
            "country": "my",
            "category": "technology",
        },
        # 全球主要新闻市场
        "us-top": {
            "name": "US Top Headlines",
            "country": "us",
            "category": "general",
        },
        "us-business": {
            "name": "US Business",
            "country": "us",
            "category": "business",
        },
        "us-tech": {
            "name": "US Tech",
            "country": "us",
            "category": "technology",
        },
        "gb-top": {
            "name": "UK Top Headlines",
            "country": "gb",
            "category": "general",
        },
        "gb-business": {
            "name": "UK Business",
            "country": "gb",
            "category": "business",
        },
        "sg-top": {
            "name": "Singapore News",
            "country": "sg",
            "category": "general",
        },
        "jp-top": {
            "name": "Japan News",
            "country": "jp",
            "category": "general",
        },
        "kr-top": {
            "name": "South Korea News",
            "country": "kr",
            "category": "general",
        },
        "cn-top": {
            "name": "China News (English)",
            "country": "cn",
            "category": "general",
        },
        "au-top": {
            "name": "Australia News",
            "country": "au",
            "category": "general",
        },
        # 按来源（知名新闻机构）
        "bbc-news": {
            "name": "BBC News",
            "sources": "bbc-news",
        },
        "cnn": {
            "name": "CNN",
            "sources": "cnn",
        },
        "reuters": {
            "name": "Reuters",
            "sources": "reuters",
        },
        "associated-press": {
            "name": "Associated Press",
            "sources": "associated-press",
        },
        "bloomberg": {
            "name": "Bloomberg",
            "sources": "bloomberg",
        },
        "the-washington-post": {
            "name": "Washington Post",
            "sources": "the-washington-post",
        },
        "the-wall-street-journal": {
            "name": "Wall Street Journal",
            "sources": "the-wall-street-journal",
        },
        "abc-news": {
            "name": "ABC News (AU)",
            "sources": "abc-news-au",
        },
        "al-jazeera-english": {
            "name": "Al Jazeera English",
            "sources": "al-jazeera-english",
        },
        "google-news": {
            "name": "Google News",
            "sources": "google-news",
        },
    }

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_base: Optional[str] = None,
    ):
        """
        初始化 NewsAPI 后端

        Args:
            api_key: NewsAPI API Key。如为 None，尝试从环境变量 NEWSAPI_API_KEY 获取
            api_base: 自定义 API 地址（可选）
        """
        self.api_key = api_key or os.environ.get("NEWSAPI_API_KEY", "")
        if not self.api_key:
            print("[NewsAPI] ⚠️ 未配置 NEWSAPI_API_KEY，NewsAPI 后端不可用")
        self.api_base = (api_base or os.environ.get("NEWSAPI_API_BASE") or self.API_BASE).rstrip("/")

    def is_available(self) -> bool:
        """检查后端是否可用（API Key 已配置）"""
        return bool(self.api_key)

    def get_configured_sources(self, source_ids: List[str]) -> List[Dict]:
        """
        获取已配置的源信息列表

        Args:
            source_ids: 配置文件中声明的源 ID 列表

        Returns:
            源配置列表
        """
        sources = []
        for sid in source_ids:
            if sid in self.COUNTRY_SOURCES:
                sources.append({"id": sid, **self.COUNTRY_SOURCES[sid]})
            else:
                print(f"[NewsAPI] ⚠️ 未知源: {sid}，跳过")
        return sources

    def fetch_data(
        self,
        source_id: str,
        source_config: Dict,
        max_retries: int = 2,
        min_retry_wait: int = 3,
        max_retry_wait: int = 5,
    ) -> Tuple[Optional[str], str, str]:
        """
        获取指定源的头条新闻

        Args:
            source_id: 源 ID
            source_config: 源配置字典
            max_retries: 最大重试次数
            min_retry_wait: 最小重试等待（秒）
            max_retry_wait: 最大重试等待（秒）

        Returns:
            (JSON响应文本, source_id, display_name) 元组
        """
        if not self.is_available():
            return None, source_id, source_config.get("name", source_id)

        # 构建请求参数
        params = {
            "apiKey": self.api_key,
            "pageSize": 50,  # 最多返回 50 条
        }

        if "sources" in source_config:
            params["sources"] = source_config["sources"]
        else:
            params["country"] = source_config.get("country", "us")
            if source_config.get("category"):
                params["category"] = source_config["category"]

        url = f"{self.api_base}/top-headlines"
        display_name = source_config.get("name", source_id)

        retries = 0
        while retries <= max_retries:
            try:
                response = requests.get(
                    url,
                    params=params,
                    headers={
                        "User-Agent": "TrendRadar/2.0 (NewsAPI Backend; https://github.com/sansan0/TrendRadar)",
                        "Accept": "application/json",
                    },
                    timeout=15,
                )

                if response.status_code == 401:
                    print(f"[NewsAPI] {display_name}: API Key 无效")
                    return None, source_id, display_name
                elif response.status_code == 429:
                    print(f"[NewsAPI] {display_name}: 请求频率超限，自动等待重试...")
                    retries += 1
                    if retries <= max_retries:
                        wait = min_retry_wait + random.uniform(0, max_retry_wait - min_retry_wait)
                        print(f"  {wait:.1f}秒后重试...")
                        time.sleep(wait)
                    continue

                response.raise_for_status()
                data = response.json()

                if data.get("status") != "ok":
                    raise ValueError(f"API 状态异常: {data.get('status')}")

                total = data.get("totalResults", 0)
                print(f"[NewsAPI] {display_name}: 获取 {total} 条")
                return response.text, source_id, display_name

            except requests.Timeout:
                print(f"[NewsAPI] {display_name}: 请求超时")
                return None, source_id, display_name
            except requests.RequestException as e:
                retries += 1
                if retries <= max_retries:
                    base_wait = random.uniform(min_retry_wait, max_retry_wait)
                    additional_wait = (retries - 1) * random.uniform(1, 2)
                    wait_time = base_wait + additional_wait
                    print(f"[NewsAPI] {display_name}: {e}. {wait_time:.2f}秒后重试...")
                    time.sleep(wait_time)
                else:
                    print(f"[NewsAPI] {display_name}: {e}")
                    return None, source_id, display_name
            except Exception as e:
                print(f"[NewsAPI] {display_name}: 未知错误: {e}")
                return None, source_id, display_name

        return None, source_id, display_name

    def parse_response(self, response_text: str) -> Dict:
        """
        将 NewsAPI 响应解析为 trendradar 内部格式

        Returns:
            {title: {"ranks": [index], "url": str, "mobileUrl": str}}
        """
        results = {}
        try:
            data = json.loads(response_text)
            for index, article in enumerate(data.get("articles", []), 1):
                title = article.get("title", "").strip()
                if not title:
                    continue
                url = article.get("url", "")
                # NewsAPI 没有 mobileUrl，复用 url
                results[title] = {
                    "ranks": [index],
                    "url": url,
                    "mobileUrl": url,
                }
        except json.JSONDecodeError:
            print("[NewsAPI] JSON 解析失败")
        return results

    def crawl_websites(
        self,
        source_mapping: Dict[str, str],
        request_interval: int = 2000,
    ) -> Tuple[Dict, Dict, List]:
        """
        批量爬取多个 NewsAPI 源

        Args:
            source_mapping: {source_id: display_name} 映射
            request_interval: 请求间隔（毫秒）

        Returns:
            (results, id_to_name, failed_ids) — 结果格式与 DataFetcher.crawl_websites 一致
        """
        results = {}
        id_to_name = {}
        failed_ids = []

        source_ids = list(source_mapping.keys())
        for i, source_id in enumerate(source_ids):
            config = self.COUNTRY_SOURCES.get(source_id, {})
            if not config:
                failed_ids.append(source_id)
                id_to_name[source_id] = source_mapping[source_id]
                continue

            response_text, sid, name = self.fetch_data(source_id, config)
            id_to_name[sid] = name

            if response_text:
                parsed = self.parse_response(response_text)
                if parsed:
                    results[sid] = parsed
            else:
                failed_ids.append(sid)

            # 请求间隔
            if i < len(source_ids) - 1:
                jitter = random.randint(-100, 100)
                actual = max(500, request_interval + jitter)
                time.sleep(actual / 1000)

        print(f"[NewsAPI] 成功: {list(results.keys())}, 失败: {failed_ids}")
        return results, id_to_name, failed_ids
