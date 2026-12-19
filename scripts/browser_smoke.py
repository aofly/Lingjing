"""Optional end-to-end checks against the generated site, using a local Chrome."""
import json
import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1] / '.output/public'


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
    snapshot = json.loads((ROOT / 'epoch.json').read_text())
    cohort = snapshot['models']
    errors = []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('response', lambda r: errors.append(r.url) if r.status >= 400 else None)
    points = page.locator('.chart-stage circle[data-id]')
    chart = page.locator('#panorama')

    def button(name):
        chart.get_by_role('button', name=name, exact=True).click()

    # Hydration, including restoration of deep links on a cold load.
    page.goto(base + '/?scope=all#panorama')
    expect(points).to_have_count(len(cohort))
    for test in snapshot['tests']:
        page.get_by_label('纵轴指标').select_option(test)
        expect(points).to_have_count(sum(test in row['runs'] for row in cohort))
    page.get_by_label('横轴维度').select_option('gpqa')
    expect(points).to_have_count(sum({'gpqa', 'chess'} <= row['runs'].keys() for row in cohort))
    button('重置全景图')
    button('自选')
    button('系列')
    for series in ['Claude Opus', 'Claude Sonnet']:
        page.locator('.pick-list button').filter(has_text=series).click()
    button('查看所选模型')
    expect(points).to_have_count(sum(r['series'] in ['Claude Opus', 'Claude Sonnet'] for r in cohort))
    button('数据表')
    page.locator('.data-line').nth(1).locator('button').first.click()
    expect(page.locator('.point-tip strong')).to_be_visible()
    button('关闭详情')
    button('播放演进')
    button('暂停回放')
    button('结束回放')
    page.set_viewport_size({'width': 375, 'height': 812})
    page.goto(base + '/?focus=openai/gpt-5#panorama')
    expect(page.locator('.point-tip strong')).to_have_text('GPT-5')
    assert page.evaluate('document.body.scrollWidth <= innerWidth')
    page.locator('.point-actions a').click()
    expect(page.get_by_role('heading', name='Epoch 能力评测')).to_be_visible()
    page.goto(base + '/timeline/')
    expect(page.locator('.chart svg').first).to_be_visible()
    page.goto(base + '/rankings/?metric=score')
    page.get_by_role('button', name='费用分析').click()
    expect(page.locator('.chart svg').first).to_be_visible()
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

