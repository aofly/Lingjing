"""Optional end-to-end checks against the generated site, using a local Chrome."""
import json
import shutil
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / '.output/public'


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
    scores = json.loads((ROOT / 'eci.json').read_text())
    errors = []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('response', lambda r: errors.append(r.url) if r.status >= 400 else None)
    page.on('console', lambda msg: errors.append(msg.text[:200]) if msg.type == 'error' else None)
    page.emulate_media(reduced_motion='reduce')

    def fits():
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), page.url

    def button(name):
        return page.get_by_role('button', name=name, exact=True)

    def label(name):
        return page.get_by_label(name, exact=True)

    page.goto(base + '/')
    bars = page.locator('.column')
    expect(bars).to_have_count(len({r['brand'] for r in scores if r['brand']}))
    fits()
    button('放大地球').click()
    button('缩小地球').click()
    label('选择国家或地区').select_option('China')
    expect(page.locator('.place')).to_contain_text('参与机构')
    button('关闭地区').click()
    button('AA').click()
    expect(page.locator('#panorama')).to_contain_text('Artificial Analysis')
    button('Arena').click()
    expect(page.locator('#panorama')).to_contain_text('Arena')
    button('Epoch ECI').click()
    label('展示范围').select_option('all')
    expect(bars).to_have_count(len(scores))
    fits()
    label('评测指标').select_option('GPQA diamond')
    expect(bars).to_have_count(sum('GPQA diamond' in r['scores'] for r in scores))
    label('时间含义').select_option('run')
    page.locator('#evolution .graph').scroll_into_view_if_needed()
    expect(page.locator('#evolution .graph canvas').first).to_be_visible()
    button('权重开放性').click()
    label('评测指标').select_option('ECI')
    page.locator('.picker summary').first.click()
    page.locator('.picker').first.get_by_text('OpenAI', exact=True).click()
    button('完成').first.click()
    expect(bars).to_have_count(sum(r['brand']=='OpenAI' for r in scores))
    button('放大差距').click()
    expect(page.locator('.yaxis span').first).to_be_visible()
    button('重置').click()
    expect(bars).to_have_count(len(scores))
    page.locator('#tech').scroll_into_view_if_needed()
    label('技术指标').select_option('3')
    expect(page.locator('#tech .graph canvas').first).to_be_visible()
    button('切换深色').click()
    page.goto(base + '/models/?country=China')
    expect(label('地区筛选')).to_have_value('China')
    expect(button('切换浅色')).to_be_visible()
    button('清除筛选').click()
    label('搜索模型').fill('GPT-4o')
    expect(page.locator('.library tbody tr').first).to_contain_text('GPT-4o')
    button('收藏').first.click()
    button('加入对比').first.click()
    button('加入对比').first.click()
    page.get_by_text('去对比', exact=True).click()
    expect(page.locator('table.pair').first.locator('th')).to_have_count(3)
    expect(page.locator('main')).to_contain_text('开发机构')
    label('仅看规格差异').check()
    label('我的收藏').click()
    expect(page.locator('.library tbody tr')).to_have_count(1)
    page.locator('.library tbody a').first.click()
    expect(page.locator('main')).to_contain_text('技术档案')
    page.reload()
    expect(page.locator('main h1')).to_contain_text('GPT-4o')
    page.set_viewport_size({'width': 390, 'height': 844})
    for path in ['/', '/rankings/', '/timeline/', '/usage/', '/about/', '/compare/', '/models/']:
        page.goto(base + path)
        expect(button('切换浅色')).to_be_visible()
        if path in ['/', '/rankings/', '/timeline/']:
            expect(bars.first).to_be_visible()
            bars.first.focus()
            page.keyboard.press('ArrowRight')
            expect(bars.nth(1)).to_be_focused()
        if path == '/timeline/':
            label('地球年份').fill('1990')
            expect(page.locator('.timeworld')).to_contain_text('1990')
        if path == '/usage/':
            expect(page.locator('.usage-row').nth(1)).to_be_visible()
            button('按机构').click()
            if label('统计周期').count():
                label('统计周期').select_option('month')
        if path == '/about/':
            expect(page.locator('.source-row')).to_have_count(5)
        fits()
    assert not errors, errors

if __name__ == '__main__':
    handler = partial(StaticHandler, directory=str(ROOT))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server, sync_playwright() as pw:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'))
        try:
            smoke(browser.new_page(), f'http://127.0.0.1:{server.server_port}')
        finally:
            browser.close()
            server.shutdown()
    print('Passed: static browser interactions')

