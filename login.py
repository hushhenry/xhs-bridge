#!/usr/bin/env python3
"""
小红书登录桥接器
用 Playwright 扫码登录，提取 cookie 给 Spider_XHS 使用。

用法：
    python login.py              # 首次扫码登录
    python login.py --check      # 检查当前 cookie 是否有效
    python login.py --export     # 导出 cookie 到 .env 文件
"""

import asyncio
import json
import os
import sys
import time
from pathlib import Path

from playwright.async_api import async_playwright

# 路径配置
SCRIPT_DIR = Path(__file__).parent
BROWSER_DATA_DIR = SCRIPT_DIR / "browser_data"
COOKIE_FILE = SCRIPT_DIR / ".cookies.json"
ENV_FILE = SCRIPT_DIR / ".env"

XHS_URL = "https://www.xiaohongshu.com"


def cookies_to_string(cookies: list[dict]) -> str:
    """将 Playwright cookie 列表转成 Spider_XHS 需要的字符串格式"""
    parts = []
    for c in cookies:
        parts.append(f"{c['name']}={c['value']}")
    return "; ".join(parts)


def cookies_to_dict(cookies: list[dict]) -> dict:
    """转成 dict 方便检查关键字段"""
    return {c['name']: c['value'] for c in cookies}


async def do_login(headless: bool = False) -> str | None:
    """打开浏览器扫码登录，返回 cookie 字符串"""
    BROWSER_DATA_DIR.mkdir(parents=True, exist_ok=True)

    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            user_data_dir=str(BROWSER_DATA_DIR),
            headless=headless,
            viewport={"width": 1280, "height": 800},
            timeout=120000,
        )

        page = context.pages[0] if context.pages else await context.new_page()

        # 访问小红书
        await page.goto(XHS_URL, timeout=60000)
        await asyncio.sleep(3)

        # 检查是否已经登录
        login_btns = await page.query_selector_all('text="登录"')
        if login_btns:
            print("\n" + "=" * 50)
            print("📱 请在弹出的浏览器窗口中扫码登录小红书")
            print("   登录成功后会自动继续...")
            print("=" * 50 + "\n")

            # 点击登录按钮触发登录弹窗
            try:
                await login_btns[0].click()
            except Exception:
                pass

            # 等待登录成功（最长 3 分钟）
            max_wait = 180
            waited = 0
            while waited < max_wait:
                await asyncio.sleep(5)
                waited += 5
                still_login = await page.query_selector_all('text="登录"')
                if not still_login:
                    print("✅ 登录成功！")
                    break
            else:
                print("❌ 登录超时，请重试")
                await context.close()
                return None
        else:
            print("✅ 检测到已有登录状态")

        # 提取 cookies
        cookies = await context.cookies()
        cookie_str = cookies_to_string(cookies)
        cookie_dict = cookies_to_dict(cookies)

        # 保存
        with open(COOKIE_FILE, "w") as f:
            json.dump({
                "cookies": cookies,
                "cookie_string": cookie_str,
                "saved_at": time.time(),
            }, f, ensure_ascii=False, indent=2)
        print(f"💾 Cookie 已保存到 {COOKIE_FILE}")

        # 检查关键字段
        key_fields = ["a1", "web_session", "webId"]
        missing = [k for k in key_fields if k not in cookie_dict]
        if missing:
            print(f"⚠️  缺少关键 cookie 字段: {missing}，可能登录未完成")

        await context.close()
        return cookie_str


async def check_cookie() -> bool:
    """检查保存的 cookie 是否还有效"""
    if not COOKIE_FILE.exists():
        print("❌ 没有找到已保存的 cookie，请先运行 login.py 登录")
        return False

    with open(COOKIE_FILE) as f:
        data = json.load(f)

    cookie_str = data["cookie_string"]
    cookie_dict = {c['name']: c['value'] for c in data["cookies"]}

    # 用 Playwright 带 cookie 访问检查登录状态
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()

        # 设置 cookie
        await context.add_cookies(data["cookies"])

        page = await context.new_page()
        await page.goto(XHS_URL, timeout=60000)
        await asyncio.sleep(3)

        login_btns = await page.query_selector_all('text="登录"')
        is_valid = len(login_btns) == 0

        if is_valid:
            print("✅ Cookie 有效，已登录")
        else:
            print("❌ Cookie 已过期，需要重新登录")

        await browser.close()
        return is_valid


def export_env():
    """将 cookie 导出到 .env 文件供 Spider_XHS 使用"""
    if not COOKIE_FILE.exists():
        print("❌ 没有找到已保存的 cookie，请先运行 login.py 登录")
        return

    with open(COOKIE_FILE) as f:
        data = json.load(f)

    cookie_str = data["cookie_string"]

    # 写入 .env
    with open(ENV_FILE, "w") as f:
        f.write(f"COOKIES={cookie_str}\n")
        f.write(f"# saved_at: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")

    print(f"💾 Cookie 已导出到 {ENV_FILE}")
    print(f"   Spider_XHS 可以直接读取使用")


def get_cookie_string() -> str | None:
    """获取当前保存的 cookie 字符串（供其他模块调用）"""
    if not COOKIE_FILE.exists():
        return None
    with open(COOKIE_FILE) as f:
        data = json.load(f)
    return data.get("cookie_string")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "--check":
            asyncio.run(check_cookie())
        elif sys.argv[1] == "--export":
            export_env()
        elif sys.argv[1] == "--headless":
            asyncio.run(do_login(headless=True))
        else:
            print(f"未知参数: {sys.argv[1]}")
            print("用法: python login.py [--check|--export|--headless]")
    else:
        asyncio.run(do_login())
