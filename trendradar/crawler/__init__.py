# coding=utf-8
"""
爬虫模块 - 数据抓取功能

支持多后端数据源:
  - DataFetcher: 原始 NewsNow API 后端（向后兼容）
  - MultiBackendDataFetcher: 多后端数据获取器（推荐）
    支持 newsnow 和 newsapi 等后端
"""
from trendradar.crawler.fetcher import DataFetcher
from trendradar.crawler.multi_fetcher import MultiBackendDataFetcher

__all__ = ["DataFetcher", "MultiBackendDataFetcher"]
