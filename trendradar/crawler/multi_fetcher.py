# coding=utf-8
"""
多后端数据获取器

支持多个新闻数据后端，按配置自动路由到对应后端。
内置后端:
  - newsnow: 默认 NewsNow API 后端（中文平台热榜）
  - newsapi: NewsAPI.org 后端（全球英文头条）

配置示例 (config.yaml):
```yaml
platforms:
  enabled: true
  sources:
    - id: "weibo"
      name: "微博"
      # backend: "newsnow"  (默认)
    - id: "my-top"
      name: "Malaysia News"
      backend: "newsapi"   # 指定后端
```
"""
import os
import random
import time
from typing import Dict, List, Tuple, Optional, Union

from trendradar.crawler.fetcher import DataFetcher as NewsNowFetcher


class MultiBackendDataFetcher:
    """
    多后端数据获取器

    支持多个新闻数据后端，根据配置自动选择合适的后端。
    保持向后兼容，可用作 DataFetcher 的平替。
    """

    DEFAULT_API_URL = NewsNowFetcher.DEFAULT_API_URL

    def __init__(
        self,
        proxy_url: Optional[str] = None,
        api_url: Optional[str] = None,
    ):
        """
        初始化数据获取器

        Args:
            proxy_url: 代理服务器 URL（可选，传给 newsnow 后端）
            api_url: NewsNow API 地址（可选）
        """
        self.proxy_url = proxy_url
        self.api_url = api_url

        # 初始化各后端
        self._newsnow = NewsNowFetcher(proxy_url=proxy_url, api_url=api_url)
        self._newsapi = None  # lazy init

    def _get_newsapi(self):
        """懒加载 NewsAPI 后端"""
        if self._newsapi is None:
            from trendradar.crawler.backends.newsapi import NewsAPIBackend
            self._newsapi = NewsAPIBackend()
        return self._newsapi

    def crawl_websites(
        self,
        ids_list: List[Union[str, Tuple[str, str, str]]],
        request_interval: int = 100,
    ) -> Tuple[Dict, Dict, List]:
        """
        批量爬取数据，按后端分组处理

        ids_list 支持 3 元组格式: (platform_id, display_name, backend_name)
        如不传 backend_name，默认为 "newsnow"。

        Args:
            ids_list: 平台ID列表，每个元素可以是:
                - str: 只有ID（默认后端 "newsnow"）
                - (id, name): ID和名称（默认后端 "newsnow"）
                - (id, name, backend): ID、名称和后端
            request_interval: 请求间隔（毫秒）

        Returns:
            (results, id_to_name, failed_ids)
            results: {platform_id: {title: {ranks, url, mobileUrl}}}
        """
        # 按后端分组
        newsnow_ids: List[Union[str, Tuple[str, str]]] = []
        newsapi_sources: Dict[str, str] = {}

        for item in ids_list:
            if isinstance(item, tuple):
                if len(item) >= 3:
                    pid, pname, pbackend = item[:3]
                else:
                    pid, pname = item
                    pbackend = "newsnow"
            else:
                pid = item
                pname = pid
                pbackend = "newsnow"

            if pbackend == "newsapi":
                newsapi_sources[pid] = pname
            else:
                newsnow_ids.append((pid, pname))

        all_results: Dict = {}
        all_id_to_name: Dict = {}
        all_failed_ids: List = []

        # 1. NewsNow 源
        if newsnow_ids:
            print(f"[Crawler] 使用 newsnow 后端抓取 {len(newsnow_ids)} 个源...")
            results, id_to_name, failed_ids = self._newsnow.crawl_websites(
                newsnow_ids, request_interval
            )
            all_results.update(results)
            all_id_to_name.update(id_to_name)
            all_failed_ids.extend(failed_ids)

        # 2. NewsAPI 源
        if newsapi_sources:
            print(f"[Crawler] 使用 newsapi 后端抓取 {len(newsapi_sources)} 个源...")
            newsapi = self._get_newsapi()
            if newsapi.is_available():
                results, id_to_name, failed_ids = newsapi.crawl_websites(
                    newsapi_sources, request_interval
                )
                all_results.update(results)
                all_id_to_name.update(id_to_name)
                all_failed_ids.extend(failed_ids)
            else:
                print("[Crawler] ⚠️ NewsAPI 后端不可用（未配置 NEWSAPI_API_KEY），跳过所有 NewsAPI 源")
                all_failed_ids.extend(newsapi_sources.keys())
                all_id_to_name.update(newsapi_sources)

        return all_results, all_id_to_name, all_failed_ids
