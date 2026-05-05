"""
小黑盒 API 客户端 - 负责与永劫无间小黑盒API通信（支持多数据源自动回退）
"""

import aiohttp
import traceback
from astrbot.api import logger


class NarakaAPIClient:
    """永劫无间小黑盒 API 客户端"""

    def __init__(self, base_url: str, data_source_priority: list = None):
        self.base_url = base_url.rstrip("/")
        self.data_source_priority = data_source_priority or ["drivod", "heybox"]

    async def _request_source(self, name: str, source: str) -> dict:
        """请求指定数据源"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/player",
                    json={"name": name},
                    params={"source": source},
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        if data.get("status") == "ok":
                            return data
                        else:
                            return {
                                "error": True,
                                "message": data.get("msg", f"{source} 查询失败"),
                            }
                    elif resp.status == 404:
                        return {"error": True, "message": f"未找到该玩家 ({source})"}
                    elif resp.status == 429:
                        return {"error": True, "message": f"请求过于频繁 ({source})"}
                    elif resp.status == 502:
                        return {"error": True, "message": f"{source} API调用失败，请稍后再试"}
                    else:
                        detail = ""
                        try:
                            err_data = await resp.json()
                            detail = err_data.get("detail", "")
                        except Exception:
                            pass
                        return {
                            "error": True,
                            "message": f"查询失败 (HTTP {resp.status}){': ' + detail if detail else ''} ({source})",
                        }
        except aiohttp.ClientConnectorError:
            logger.error(f"[Naraka] 无法连接到API服务器: {self.base_url}", exc_info=True)
            return {
                "error": True,
                "message": f"无法连接到API服务器 ({self.base_url})",
            }
        except Exception as e:
            logger.error(f"[Naraka] 查询异常: {e}\n{traceback.format_exc()}")
            return {"error": True, "message": f"查询异常 ({source}): {str(e)}"}

    async def query_player(self, name: str) -> dict:
        """查询玩家基础数据，按优先级自动切换数据源"""
        last_error = None
        for source in self.data_source_priority:
            logger.debug(f"[Naraka] 尝试数据源: {source}")
            result = await self._request_source(name, source)
            if not result.get("error"):
                logger.info(f"[Naraka] 数据源 {source} 查询成功")
                return result
            else:
                logger.warning(f"[Naraka] 数据源 {source} 失败: {result.get('message')}")
                if "无法连接到API服务器" in str(result.get("message", "")):
                    return result
                last_error = result

        return last_error or {"error": True, "message": "所有数据源均查询失败"}

    async def query_player_heroes(self, name: str, source: str = "heybox") -> dict:
        """
        查询玩家英雄详细数据（暂仅支持 heybox 源）
        用法：返回英雄列表详细信息，包括单英雄统计
        """
        try:
            async with aiohttp.ClientSession() as session:
                # API 端点：/player/heroes 需要 player name，并可指定 hero_id（不指定则返回全部）
                async with session.post(
                    f"{self.base_url}/player/heroes",
                    json={"name": name},
                    params={"source": source},
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        if data.get("status") == "ok":
                            return data
                        return {"error": True, "message": data.get("msg", "英雄数据查询失败")}
                    else:
                        return {"error": True, "message": f"查询英雄数据失败 (HTTP {resp.status})"}
        except Exception as e:
            logger.error(f"[Naraka] 查询英雄数据异常: {e}", exc_info=True)
            return {"error": True, "message": f"查询异常: {str(e)}"}

    async def health_check(self) -> dict:
        """健康检查"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.base_url}/health", timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    if resp.status == 200:
                        return await resp.json()
                    return {"status": "error", "detail": f"HTTP {resp.status}"}
        except Exception as e:
            logger.error(f"[Naraka] 健康检查失败: {e}", exc_info=True)
            return {"status": "error", "detail": str(e)}