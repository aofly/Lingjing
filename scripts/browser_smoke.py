"""Optional end-to-end checks against the generated site, using a local Chrome."""

import json
import shutil
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = (
    Path(sys.argv[1]).resolve()
    if len(sys.argv) > 1
    else Path(__file__).resolve().parents[1] / ".output/public"
)


class StaticServer(ThreadingHTTPServer):
    # Nuxt can prefetch a full viewport of links concurrently. The Python 3.12
    # default listen backlog of five connections is too small for these bursts.
    request_queue_size = 128


class StaticHandler(SimpleHTTPRequestHandler):
    def copyfile(self, source, outputfile):
        # Navigating away can cancel speculative asset requests.
        try:
            super().copyfile(source, outputfile)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, *args):
        pass


def smoke(page, base):
    expect.set_options(timeout=12000)
    scores = json.loads((ROOT / "eci.json").read_text())
    errors = []
    pending = set()
    failures = []

    def request_failed(request):
        pending.discard(request)
        failures.append((request.url, request.failure))

    page.on("request", lambda request: pending.add(request))
    page.on("requestfinished", lambda request: pending.discard(request))
    page.on("requestfailed", request_failed)
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
    page.on("console", lambda msg: errors.append(msg.text[:200]) if msg.type == "error" else None)
    page.emulate_media(reduced_motion="reduce")

    def fits():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), page.url

    def button(name):
        return page.get_by_role("button", name=name, exact=True)

    def label(name):
        return page.get_by_label(name, exact=True)

    import os

    output = os.getenv("LINGJING_SCREENSHOTS")
    page.set_default_timeout(18000)

    def capture(name):
        if output:
            page.wait_for_timeout(550)
            page.screenshot(path=Path(output) / (name + ".png"))

    def visit(path):
        # A page can start new requests after its initial networkidle event,
        # particularly on chart selection or scrolling into a profile grid.
        if page.url.startswith(base):
            page.evaluate(
                "() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve(true))))"
            )
            for _ in range(150):
                if not pending:
                    break
                page.wait_for_timeout(50)
            assert not pending, [request.url for request in pending]
        page.goto(base + path)
        page.wait_for_load_state("networkidle")
        fits()

    page.set_viewport_size({"width": 1440, "height": 1040})
    visit("/")
    bars = page.locator(".column")
    expect(bars).to_have_count(30)
    expect(page.locator(".globe-loading")).to_have_count(0)
    assert page.locator(".sources button").all_text_contents() == ["Artificial Analysis", "Arena", "Epoch AI"]
    assert not label("历史评测快照").count()
    assert not button("收藏").count()
    assert page.locator(".bar-scroll").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
    capture("home")
    button("放大地球").click()
    button("缩小地球").click()
    button("旋转地球").click()
    globe = page.locator(".globe canvas")
    bounds = globe.bounding_box()
    x, y = bounds["x"] + bounds["width"] / 2, bounds["y"] + bounds["height"] / 2
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + 90, y + 30, steps=6)
    page.mouse.up()
    expect(button("旋转地球")).to_be_visible()
    expect(page.locator(".pin").first).to_be_visible()
    page.locator(".pin").first.click()
    expect(page.locator(".place")).to_be_visible()
    button("关闭地区").click()
    label("选择国家或地区").select_option("China")
    expect(page.locator(".place")).to_contain_text("参与厂商与研究机构")
    button("关闭地区").click()
    for name in ("芯片进口", "GPU 集群", "数据中心"):
        button(name).first.click()
        label("选择国家或地区").select_option("United States of America")
        expect(page.locator(".site-link").first).to_be_visible()
        if name == "GPU 集群":
            expect(page.locator(".place")).to_contain_text("上游参考坐标")
            page.locator(".site-link").first.hover()
            capture("clusters")
        if name == "数据中心":
            capture("atlas")
        button("关闭地区").click()
    button("模型").first.click()
    button("Artificial Analysis").click()
    expect(page.locator("#panorama")).to_contain_text("Artificial Analysis")
    button("Arena").click()
    expect(bars).to_have_count(30)
    page.locator("#panorama").evaluate("el=>el.scrollIntoView()")
    bars.first.hover()
    expect(page.locator("#panorama .focus-strip")).to_contain_text("置信区间")
    capture("ranking")
    label("展示范围").select_option("best")
    expect(bars).to_have_count(
        len({r["brand"] for r in json.loads((ROOT / "arena.json").read_text()) if r["brand"]})
    )
    label("展示范围").select_option("top")
    label("评测指标").select_option("text_style_control/chinese")
    expect(bars.first).to_be_visible()
    label("评测指标").select_option("text_style_control")
    page.locator("#evolution").evaluate("el=>el.scrollIntoView()")
    expect(page.locator("#evolution canvas").first).to_be_visible()
    label("历史榜单日期").fill("1")
    capture("history")
    page.get_by_text("当期完整榜单", exact=True).click()
    expect(page.locator("#evolution tbody tr").first).to_be_visible()
    page.get_by_text("当期完整榜单", exact=True).click()
    page.locator("#price").evaluate("el=>el.scrollIntoView()")
    expect(page.locator("#price canvas").first).to_be_visible()
    capture("price")
    button("输入与输出").click()
    button("输出价格").click()
    button("Epoch AI").click()
    label("展示范围").select_option("all")
    expect(bars).to_have_count(len(scores))
    label("评测指标").select_option("GPQA diamond")
    expect(bars).to_have_count(sum("GPQA diamond" in r["scores"] for r in scores))
    label("时间含义").select_option("run")
    button("权重开放性").click()
    label("评测指标").select_option("ECI")
    page.locator(".picker summary").first.click()
    page.locator(".picker").first.get_by_text("OpenAI", exact=True).click()
    button("完成").first.click()
    expect(bars).to_have_count(sum(r["brand"] == "OpenAI" for r in scores))
    button("放大差距").click()
    expect(page.locator(".yaxis span").first).to_be_visible()
    button("重置").click()
    expect(bars).to_have_count(len(scores))
    page.locator("#evolution").evaluate("el=>el.scrollIntoView()")
    expect(page.locator("#evolution canvas").first).to_be_visible()
    capture("frontier")
    label("按名称前缀探索模型系列").fill("Claude")
    expect(page.locator("#evolution table tbody tr").first).to_contain_text("Claude")
    visit("/models/?country=China")
    expect(label("地区筛选")).to_have_value("China")
    button("清除筛选").click()
    for name in ("DeepSeek V4.1 Flash 1214", "MiniMax M4"):
        label("搜索模型").fill(name)
        expect(page.locator(".library tbody tr").first).to_contain_text(name)
        button("加入对比").first.click()
    page.get_by_text("去对比", exact=True).click()
    expect(page.locator("table.pair").first.locator("th")).to_have_count(3)
    expect(page.locator("main")).to_contain_text("API 价格")
    capture("compare")
    label("仅看规格差异").check()
    page.locator("table.pair a").first.click()
    expect(page.locator("main h1")).to_contain_text("DeepSeek")
    expect(page.locator("main")).to_contain_text("OpenRouter")
    button("清空对比").click()
    capture("profile")
    for path in (
        "models",
        "usage",
        "about",
        "rankings",
        "industry",
        "compute",
        "hardware",
        "impact",
        "timeline",
    ):
        visit("/" + path + "/")
        capture(path)
        if path in ("industry", "compute", "hardware", "impact"):
            expect(page.locator(".study canvas").first).to_be_visible()
            page.locator(".study-leader").first.click()
            expect(button("关闭详情")).to_be_visible()
            button("关闭详情").click()
            page.locator(".study tbody button").first.click()
            expect(button("关闭详情")).to_be_visible()
            for tab in page.locator(".indicator-tabs button").all():
                title = tab.inner_text()
                tab.click()
                expect(page.locator(".study h2").first).to_have_text(title)
                expect(page.locator(".study canvas").first).to_be_visible()
                fits()
            if path == "hardware":
                capture("supply")
        if path == "usage":
            button("按厂商").click()
            if label("统计周期").count():
                label("统计周期").select_option("month")
        if path == "timeline":
            label("地球年份").fill("1990")
            expect(page.locator(".timeworld")).to_contain_text("1990")
            button("训练规模").click()
            label("技术指标").select_option("3")
            expect(page.locator("#tech canvas").first).to_be_visible()
            label("技术指标").select_option("1")
            button("与 ECI 能力对照").click()
            expect(page.locator("#tech")).to_contain_text("相关性不代表因果")
            page.locator("#tech").evaluate("el=>el.scrollIntoView()")
            capture("training")
    visit("/")
    button("切换深色").click()
    expect(button("切换浅色")).to_be_visible()
    capture("dark")
    page.set_viewport_size({"width": 390, "height": 844})
    for path in [
        "",
        "rankings",
        "timeline",
        "usage",
        "about",
        "compare",
        "models",
        "industry",
        "compute",
        "hardware",
        "impact",
    ]:
        visit("/" + path + ("/" if path else ""))
        expect(button("切换浅色")).to_be_visible()
        if path in ["", "rankings"]:
            expect(bars.first).to_be_visible()
            bars.first.focus()
            page.keyboard.press("ArrowRight")
            expect(bars.nth(1)).to_be_focused()
            page.evaluate("scrollTo(0,0)")
        capture((path or "home") + "-mobile")
        fits()
    assert not errors, (errors, failures)


if __name__ == "__main__":
    handler = partial(StaticHandler, directory=str(ROOT))
    with StaticServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(
            executable_path=shutil.which("google-chrome") or shutil.which("chromium")
        )
        try:
            smoke(browser.new_page(), f"http://127.0.0.1:{server.server_port}")
        finally:
            browser.close()
            server.shutdown()
    print("Passed: static browser interactions")
