from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
import httpx
import time
from app.config import settings, logger, update_env_file
from app.utils.cloudflare_bypass import cf_bypasser
from app.services.download_service import download_manager

router = APIRouter()


class SettingsResponse(BaseModel):
    USE_PROXY: bool
    PROXY_URL: Optional[str] = ""
    USE_DOWNLOAD_PROXY: bool
    DOWNLOAD_PROXY_URL: Optional[str] = ""
    CLOUDFLARE_BYPASS_SERVICE_URL: str
    ENABLE_CF_KEEPALIVE: bool
    CF_KEEPALIVE_INTERVAL: int
    HANIME_BASE_URL: str
    DOWNLOAD_PATH: str
    DB_PATH: str
    LOG_LEVEL: str
    MAX_CONCURRENT_DOWNLOADS: int
    DOWNLOAD_SPEED_LIMIT: int
    AUTO_GROUP_BY_SERIES: bool
    DEFAULT_DOWNLOAD_RESOLUTION: str


class SettingsUpdateRequest(BaseModel):
    USE_PROXY: Optional[bool] = None
    PROXY_URL: Optional[str] = None
    USE_DOWNLOAD_PROXY: Optional[bool] = None
    DOWNLOAD_PROXY_URL: Optional[str] = None
    CLOUDFLARE_BYPASS_SERVICE_URL: Optional[str] = None
    ENABLE_CF_KEEPALIVE: Optional[bool] = None
    CF_KEEPALIVE_INTERVAL: Optional[int] = None
    HANIME_BASE_URL: Optional[str] = None
    LOG_LEVEL: Optional[str] = None
    MAX_CONCURRENT_DOWNLOADS: Optional[int] = None
    DOWNLOAD_SPEED_LIMIT: Optional[int] = None
    AUTO_GROUP_BY_SERIES: Optional[bool] = None
    DEFAULT_DOWNLOAD_RESOLUTION: Optional[str] = None


class TestProxyRequest(BaseModel):
    proxy_url: Optional[str] = None


class TestCFRequest(BaseModel):
    service_url: Optional[str] = None
    proxy_url: Optional[str] = None


@router.get("", response_model=SettingsResponse)
async def get_settings():
    """获取当前系统运行时配置"""
    return SettingsResponse(
        USE_PROXY=settings.USE_PROXY,
        PROXY_URL=settings.PROXY_URL or "",
        USE_DOWNLOAD_PROXY=settings.USE_DOWNLOAD_PROXY,
        DOWNLOAD_PROXY_URL=settings.DOWNLOAD_PROXY_URL or "",
        CLOUDFLARE_BYPASS_SERVICE_URL=settings.CLOUDFLARE_BYPASS_SERVICE_URL or "",
        ENABLE_CF_KEEPALIVE=settings.ENABLE_CF_KEEPALIVE,
        CF_KEEPALIVE_INTERVAL=settings.CF_KEEPALIVE_INTERVAL,
        HANIME_BASE_URL=settings.HANIME_BASE_URL,
        DOWNLOAD_PATH=str(settings.DOWNLOAD_PATH),
        DB_PATH=str(settings.DB_PATH),
        LOG_LEVEL=settings.LOG_LEVEL,
        MAX_CONCURRENT_DOWNLOADS=settings.MAX_CONCURRENT_DOWNLOADS,
        DOWNLOAD_SPEED_LIMIT=settings.DOWNLOAD_SPEED_LIMIT,
        AUTO_GROUP_BY_SERIES=settings.AUTO_GROUP_BY_SERIES,
        DEFAULT_DOWNLOAD_RESOLUTION=settings.DEFAULT_DOWNLOAD_RESOLUTION,
    )


@router.post("")
async def update_settings(payload: SettingsUpdateRequest):
    """更新配置、持久化至 .env 并立即热加载生效"""
    env_updates: Dict[str, Any] = {}

    if payload.USE_PROXY is not None:
        settings.USE_PROXY = payload.USE_PROXY
        env_updates["USE_PROXY"] = str(payload.USE_PROXY)

    if payload.PROXY_URL is not None:
        settings.PROXY_URL = payload.PROXY_URL.strip() if payload.PROXY_URL else ""
        env_updates["PROXY_URL"] = settings.PROXY_URL

    if payload.USE_DOWNLOAD_PROXY is not None:
        settings.USE_DOWNLOAD_PROXY = payload.USE_DOWNLOAD_PROXY
        env_updates["USE_DOWNLOAD_PROXY"] = str(payload.USE_DOWNLOAD_PROXY)

    if payload.DOWNLOAD_PROXY_URL is not None:
        settings.DOWNLOAD_PROXY_URL = payload.DOWNLOAD_PROXY_URL.strip() if payload.DOWNLOAD_PROXY_URL else ""
        env_updates["DOWNLOAD_PROXY_URL"] = settings.DOWNLOAD_PROXY_URL

    if payload.CLOUDFLARE_BYPASS_SERVICE_URL is not None:
        settings.CLOUDFLARE_BYPASS_SERVICE_URL = payload.CLOUDFLARE_BYPASS_SERVICE_URL.strip().rstrip('/')
        env_updates["CLOUDFLARE_BYPASS_SERVICE_URL"] = settings.CLOUDFLARE_BYPASS_SERVICE_URL

    if payload.ENABLE_CF_KEEPALIVE is not None:
        settings.ENABLE_CF_KEEPALIVE = payload.ENABLE_CF_KEEPALIVE
        env_updates["ENABLE_CF_KEEPALIVE"] = str(payload.ENABLE_CF_KEEPALIVE)

    if payload.CF_KEEPALIVE_INTERVAL is not None:
        settings.CF_KEEPALIVE_INTERVAL = max(60, payload.CF_KEEPALIVE_INTERVAL)
        env_updates["CF_KEEPALIVE_INTERVAL"] = str(settings.CF_KEEPALIVE_INTERVAL)

    if payload.HANIME_BASE_URL is not None:
        settings.HANIME_BASE_URL = payload.HANIME_BASE_URL.strip().rstrip('/')
        env_updates["HANIME_BASE_URL"] = settings.HANIME_BASE_URL

    if payload.LOG_LEVEL is not None:
        settings.LOG_LEVEL = payload.LOG_LEVEL.upper()
        env_updates["LOG_LEVEL"] = settings.LOG_LEVEL

    if payload.MAX_CONCURRENT_DOWNLOADS is not None:
        settings.MAX_CONCURRENT_DOWNLOADS = max(1, payload.MAX_CONCURRENT_DOWNLOADS)
        env_updates["MAX_CONCURRENT_DOWNLOADS"] = str(settings.MAX_CONCURRENT_DOWNLOADS)
        download_manager.update_concurrency_limit(settings.MAX_CONCURRENT_DOWNLOADS)

    if payload.DOWNLOAD_SPEED_LIMIT is not None:
        settings.DOWNLOAD_SPEED_LIMIT = max(0, payload.DOWNLOAD_SPEED_LIMIT)
        env_updates["DOWNLOAD_SPEED_LIMIT"] = str(settings.DOWNLOAD_SPEED_LIMIT)

    if payload.AUTO_GROUP_BY_SERIES is not None:
        settings.AUTO_GROUP_BY_SERIES = payload.AUTO_GROUP_BY_SERIES
        env_updates["AUTO_GROUP_BY_SERIES"] = str(payload.AUTO_GROUP_BY_SERIES)

    if payload.DEFAULT_DOWNLOAD_RESOLUTION is not None:
        res = payload.DEFAULT_DOWNLOAD_RESOLUTION.strip().lower()
        if res in ("1080p", "720p", "480p"):
            settings.DEFAULT_DOWNLOAD_RESOLUTION = res
            env_updates["DEFAULT_DOWNLOAD_RESOLUTION"] = res

    # 1. 持久化写回 .env
    if env_updates:
        update_env_file(env_updates)

    # 2. 热重载 CloudflareBypasser（包含重新评估代理和重启保活心跳）
    await cf_bypasser.reload()

    # 3. 关闭下载 HTTP 连接池，确保后续下载任务应用最新的下载代理设置
    await download_manager.close_http_clients()

    return {
        "success": True,
        "message": "配置保存成功并已热加载生效",
        "settings": await get_settings()
    }


@router.post("/test-proxy")
async def test_proxy(payload: TestProxyRequest):
    """测试指定或当前代理的连通性"""
    target_proxy = (payload.proxy_url or settings.PROXY_URL or "").strip()
    if not target_proxy:
        raise HTTPException(status_code=400, detail="未提供代理地址且当前未配置代理")

    start_time = time.time()
    try:
        async with httpx.AsyncClient(proxies=target_proxy, timeout=8.0) as client:
            resp = await client.get("https://www.google.com", follow_redirects=True)
            latency = int((time.time() - start_time) * 1000)
            return {
                "success": True,
                "latency_ms": latency,
                "message": f"代理连通正常，延迟: {latency}ms (HTTP {resp.status_code})"
            }
    except Exception as e:
        latency = int((time.time() - start_time) * 1000)
        return {
            "success": False,
            "latency_ms": latency,
            "message": f"代理连接失败: {str(e)}"
        }


@router.post("/test-cf")
async def test_cf_bypass(payload: TestCFRequest):
    """测试指定或当前 Cloudflare Bypass 服务的连通性及过盾能力"""
    service_url = (payload.service_url or settings.CLOUDFLARE_BYPASS_SERVICE_URL or "").strip().rstrip('/')
    if not service_url:
        raise HTTPException(status_code=400, detail="未提供 CF Bypass 服务地址且当前未配置")

    proxy_url = (payload.proxy_url or settings.PROXY_URL or "").strip()
    headers = {"x-hostname": "hanime1.me"}
    if proxy_url:
        headers["x-proxy"] = proxy_url

    start_time = time.time()
    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.get(f"{service_url}/", headers=headers)
            latency = int((time.time() - start_time) * 1000)
            
            # 检测是否返回了 5s 盾特征
            if any(marker in resp.text[:5000] for marker in ["Just a moment...", "challenges.cloudflare.com"]):
                return {
                    "success": False,
                    "latency_ms": latency,
                    "message": f"Bypass 服务已连通但尚未突破 Cloudflare 盾 (耗时: {latency}ms)"
                }

            return {
                "success": True,
                "latency_ms": latency,
                "message": f"CF Bypass 验证成功，响应正常 (耗时: {latency}ms)"
            }
    except Exception as e:
        latency = int((time.time() - start_time) * 1000)
        return {
            "success": False,
            "latency_ms": latency,
            "message": f"连接 CF Bypass 服务失败: {str(e)}"
        }
