"""
永劫无间战绩查询插件 - 主入口
使用 Playwright 本地渲染二次元毛玻璃风格战绩卡片
"""

import os
import asyncio
import traceback
import html as _html_lib

from astrbot.api.event import filter, AstrMessageEvent
from astrbot.api.star import Context, Star, register
from astrbot.api import logger, AstrBotConfig
from astrbot.api.message_components import Image as ImageComp

from .api_client import NarakaAPIClient
from .renderer import PlaywrightRenderer
from .templates import build_player_card_html, build_hero_detail_html  # 假设新增模板函数


@register(
    "astrbot_plugin_naraka",
    "YourName",
    "永劫无间战绩查询插件 - ACG毛玻璃风格",
    "1.0.0",
    "https://github.com/yourname/astrbot_plugin_naraka",
)
class NarakaPlugin(Star):
    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)
        self.config = config

        # 从配置读取参数
        api_base = config.get("api_base_url", "http://localhost:8000")
        ds_priority = config.get("data_source_priority", ["drivod", "heybox"])
        self.api_client = NarakaAPIClient(api_base, data_source_priority=ds_priority)

        vw = int(config.get("viewport_width", 800) or 800)
        self.renderer = PlaywrightRenderer(viewport_width=vw)

        self._cleanup_task: asyncio.Task | None = None

    async def _ensure_cleanup(self):
        """定期清理临时渲染图片"""
        try:
            while True:
                await asyncio.sleep(300)
                await self.renderer.cleanup_old_images(max_age_seconds=300)
        except asyncio.CancelledError:
            pass

    async def _lazy_cleanup(self):
        if self._cleanup_task is None or self._cleanup_task.done():
            self._cleanup_task = asyncio.create_task(self._ensure_cleanup())

    @filter.command("永劫", alias={"naraka", "战绩", "永劫查询"})
    async def query_naraka(self, event: AstrMessageEvent, message: str = ""):
        """
        查询永劫无间玩家战绩（优先使用小程序源，可手动指定）
        用法: /naraka <玩家名> [-h] [-w] [-n <数量>] [-s <source>]
        """
        message = message.strip()
        if not message:
            yield event.plain_result(
                "⚠️ 请输入玩家名称\n\n"
                "用法: /永劫查询 <玩家名> [-h] [-w] [-n <数量>] [-s <source>]\n"
                "  -h  显示英雄数据\n"
                "  -w  显示武器数据\n"
                "  -n  比赛场数 (默认10)\n"
                "  -s  数据源 (drivod/heybox)\n\n"
                "示例: /永劫查询 冻树莓 -h -w"
            )
            return

        # 解析参数
        show_heroes = self.config.get("show_heroes", False)
        show_weapons = self.config.get("show_weapons", False)
        max_matches = int(self.config.get("max_matches", 10) or 10)
        player_name = message
        source_override = None

        tokens = message.split()
        name_parts = []
        i = 0
        while i < len(tokens):
            t = tokens[i]
            if t == "-h":
                show_heroes = True
            elif t == "-w":
                show_weapons = True
            elif t == "-n":
                if i + 1 < len(tokens):
                    try:
                        max_matches = min(int(tokens[i + 1]), 30)
                    except ValueError:
                        yield event.plain_result("⚠️ -n 参数后需要跟数字")
                        return
                    i += 1
                else:
                    yield event.plain_result("⚠️ -n 参数后需要跟比赛场数")
                    return
            elif t == "-s":
                if i + 1 < len(tokens):
                    source_override = tokens[i + 1].lower()
                    if source_override not in ("drivod", "heybox"):
                        yield event.plain_result("⚠️ -s 参数只能是 drivod 或 heybox")
                        return
                    i += 1
                else:
                    yield event.plain_result("⚠️ -s 参数后需要跟数据源名称")
                    return
            else:
                name_parts.append(t)
            i += 1
        player_name = " ".join(name_parts).strip()

        if not player_name:
            yield event.plain_result("⚠️ 请输入玩家名称")
            return

        # 调用 API（支持手动指定源）
        if source_override:
            api_data = await self.api_client._request_source(player_name, source_override)
        else:
            api_data = await self.api_client.query_player(player_name)

        if api_data.get("error"):
            yield event.plain_result(f"❌ 查询失败: {api_data.get('message', '未知错误')}")
            return

        await self._lazy_cleanup()

        try:
            vw = int(self.config.get("viewport_width", 800) or 800)
            html_str = build_player_card_html(
                data=api_data,
                show_heroes=show_heroes,
                show_weapons=show_weapons,
                max_matches=max_matches,
                viewport_width=vw,
            )
            image_path = await self.renderer.render_html_to_image(html_str)
            chain = [ImageComp.fromFileSystem(image_path)]
            yield event.chain_result(chain)

        except RuntimeError as e:
            logger.error(f"[Naraka] 渲染失败: {e}", exc_info=True)
            yield event.plain_result(
                f"❌ Playwright 渲染失败\n\n{str(e)}\n\n"
                "请确认已安装 Chromium: python -m playwright install chromium"
            )
        except Exception as e:
            logger.error(f"[Naraka] 渲染异常: {e}\n{traceback.format_exc()}")
            yield event.plain_result(f"❌ 渲染图片时出错: {str(e)}")

    @filter.command("永劫详细查询", alias={"naraka_detail", "详细查询"})
    async def query_detail(self, event: AstrMessageEvent, message: str = ""):
        """
        查询指定玩家的英雄/武器详细统计（支持数据源选择）
        用法: /naraka_detail <玩家名> [hero_id] [-s <source>]
        """
        message = message.strip()
        if not message:
            yield event.plain_result("⚠️ 请输入玩家名称\n用法: /详细查询 <玩家名> [英雄ID]")
            return

        tokens = message.split()
        player_name = tokens[0]
        hero_id = tokens[1] if len(tokens) > 1 and not tokens[1].startswith("-") else None
        source_override = None
        if "-s" in tokens:
            idx = tokens.index("-s")
            if idx + 1 < len(tokens):
                source_override = tokens[idx + 1].lower()
                if source_override not in ("drivod", "heybox"):
                    yield event.plain_result("⚠️ 数据源只能为 drivod 或 heybox")
                    return

        # 详细查询暂仅支持 heybox 源（drivod 无英雄接口）
        effective_source = source_override or "heybox"

        hero_data = await self.api_client.query_player_heroes(player_name, source=effective_source)
        if hero_data.get("error"):
            yield event.plain_result(f"❌ 英雄数据查询失败: {hero_data.get('message')}")
            return

        await self._lazy_cleanup()

        try:
            vw = int(self.config.get("viewport_width", 800) or 800)
            # 这里假设存在 build_hero_detail_html 模板（需自行实现）
            html_str = build_hero_detail_html(
                player_name=player_name,
                hero_data=hero_data,
                hero_id=hero_id,
                viewport_width=vw,
            )
            image_path = await self.renderer.render_html_to_image(html_str)
            chain = [ImageComp.fromFileSystem(image_path)]
            yield event.chain_result(chain)

        except Exception as e:
            logger.error(f"[Naraka] 英雄渲染失败: {e}", exc_info=True)
            yield event.plain_result(f"❌ 渲染失败: {str(e)}")

    @filter.command("naraka_health")
    async def health_check(self, event: AstrMessageEvent):
        """检查 API 和渲染器健康状态"""
        yield event.plain_result("🔍 正在检查服务状态...")

        api_result = await self.api_client.health_check()
        api_ok = api_result.get("status") == "healthy"
        api_msg = "✅ API 服务正常" if api_ok else f"❌ API 异常: {api_result.get('detail', '未知')}"

        try:
            await self.renderer._ensure_browser()
            pw_msg = "✅ Playwright 渲染器正常"
        except Exception as e:
            pw_msg = f"❌ Playwright 异常: {e}"

        yield event.plain_result(f"服务状态:\n{api_msg}\n{pw_msg}")

    async def terminate(self):
        """插件卸载时关闭浏览器实例"""
        logger.info("[Naraka] 插件正在卸载，关闭渲染器...")
        if self._cleanup_task:
            self._cleanup_task.cancel()
        await self.renderer.close()
        logger.info("[Naraka] 插件已卸载")