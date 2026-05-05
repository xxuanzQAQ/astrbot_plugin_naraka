import os
import uuid
import asyncio
from playwright.async_api import async_playwright, Browser, Playwright

class PlaywrightRenderer:
    def __init__(self, viewport_width: int = 800):
        self.viewport_width = viewport_width
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._lock = asyncio.Lock() # 用于防止并发初始化导致启动多个浏览器
        
        # 确保图片存放目录存在
        self.temp_dir = os.path.join(os.path.dirname(__file__), "temp_images")
        os.makedirs(self.temp_dir, exist_ok=True)

    async def _ensure_browser(self):
        """确保浏览器实例已启动（单例模式）"""
        if self._browser is None:
            async with self._lock:
                # 双重检查锁
                if self._browser is None:
                    self._playwright = await async_playwright().start()
                    # 启动无头浏览器，关闭不必要的沙盒特性以降低内存占用
                    self._browser = await self._playwright.chromium.launch(
                        headless=True,
                        args=[
                            "--no-sandbox",
                            "--disable-setuid-sandbox",
                            "--disable-dev-shm-usage", # 避免 docker 环境下内存不足
                            "--disable-gpu"
                        ]
                    )

    async def render_html_to_image(self, html_content: str) -> str:
        """渲染 HTML 并返回图片路径"""
        await self._ensure_browser()
        
        # 每次只新建一个轻量级的 Context/Page (相当于新开一个标签页)
        context = await self._browser.new_context(
            viewport={"width": self.viewport_width, "height": 100} # height 会根据内容自动扩展
        )
        page = await context.new_page()
        
        try:
            # 设置 HTML 内容
            await page.set_content(html_content, wait_until="networkidle")
            
            # 生成唯一文件名
            filename = f"naraka_{uuid.uuid4().hex}.png"
            filepath = os.path.join(self.temp_dir, filename)
            
            # 全屏截图
            await page.screenshot(path=filepath, full_page=True, type="png")
            return filepath
            
        finally:
            # 无论成功失败，必须关闭这个标签页释放内存
            await page.close()
            await context.close()

    async def cleanup_old_images(self, max_age_seconds: int = 300):
        """清理过期的临时图片（由 main.py 的后台任务调用）"""
        now = asyncio.get_event_loop().time()
        for filename in os.listdir(self.temp_dir):
            if filename.endswith(".png"):
                filepath = os.path.join(self.temp_dir, filename)
                try:
                    # 检查文件修改时间
                    mtime = os.path.getmtime(filepath)
                    import time
                    if time.time() - mtime > max_age_seconds:
                        os.remove(filepath)
                except OSError:
                    pass

    async def close(self):
        """关闭整个浏览器和 Playwright 引擎（插件卸载时调用）"""
        if self._browser:
            await self._browser.close()
            self._browser = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None