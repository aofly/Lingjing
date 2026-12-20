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
    # Current selections are editorial and stable across tasks, including missing observations.
    button('当前旗舰')
    rows = chart.locator('.board-row')
    picks = json.loads((Path(__file__).resolve().parents[1] / 'data/flagships.json').read_text())
    expect(rows).to_have_count(len(picks['brands']))
    names = chart.locator('.board-model').all_text_contents()
    page.get_by_label('纵轴指标').select_option('code')
    assert chart.locator('.board-model').all_text_contents() == names
    for i, key in enumerate(picks['brands'].values()):
        measured = any(r['id'] == key and 'code' in r['runs'] for r in cohort)
        assert ('暂无成绩' in rows.nth(i).locator('.board-score').inner_text()) != measured
    page.get_by_label('纵轴指标').select_option('eci')
    button('历史峰值')
    cutoff = '2024-12-01'
    page.get_by_label('峰值截止日期', exact=True).fill(cutoff)
    best = {}
    for r in sorted(cohort, key=lambda r: (r['date'], r['id'])):
        if r['date'] <= cutoff and r['eci'] > best.get(r['brand'], {}).get('eci', float('-inf')):
            best[r['brand']] = r
    expect(rows).to_have_count(len(best))
    assert {s.split('\n')[0] for s in chart.locator('.board-model').all_inner_texts()} == {
        r['name'] for r in best.values()
    }
    button('查看 OpenAI 全系')
    expect(points).to_have_count(sum(r['brand'] == 'OpenAI' and r['date'] <= cutoff for r in cohort))
    button('官方发布')
    page.get_by_label('筛选发布领域').select_option('science')
    catalog = json.loads((ROOT / 'models.json').read_text())
    expect(points).to_have_count(sum(m['domain'] == 'science' and bool(m['released']) for m in catalog['models']))
    # A paused share keeps its full window and its playhead while switching table/chart.
    page.goto(base + '/?scope=all&start=2024-01-01&end=2025-12-01&cut=2024-12-01#panorama')
    expected = sum('2024-01-01' <= r['date'] <= cutoff for r in cohort)
    expect(points).to_have_count(expected)
    button('数据表')
    expect(chart.locator('.data-line')).to_have_count(expected + 1)
    button('点阵分布')
    expect(points).to_have_count(expected)
    button('结束回放')
    expect(points).to_have_count(sum('2024-01-01' <= r['date'] <= '2025-12-01' for r in cohort))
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
    for name in ['当前旗舰', '历史峰值', '全部模型', '官方发布', '纪录演进']:
        button(name)
        assert page.evaluate('document.body.scrollWidth <= innerWidth'), name
    button('数据表')
    assert chart.locator('.data-grid').evaluate('el => el.scrollWidth <= el.clientWidth')
    page.goto(base + '/?focus=openai/gpt-5#panorama')
    expect(page.locator('.point-tip strong')).to_have_text('GPT-5')
    assert page.evaluate('document.body.scrollWidth <= innerWidth')
    expect(chart.locator('.docked')).to_be_visible()
    assert chart.locator('.point-tip').bounding_box()['y'] >= chart.locator('.chart-stage > svg').evaluate(
        'el => el.getBoundingClientRect().bottom')
    page.locator('.point-actions a').click()
    expect(page.get_by_role('heading', name='Epoch 能力评测')).to_be_visible()
    page.goto(base + '/timeline/')
    expect(page.locator('.chart svg').first).to_be_visible()
    page.goto(base + '/rankings/?metric=score')
    page.get_by_role('button', name='费用分析').click()
    expect(page.locator('.chart svg').first).to_be_visible()
    # Follow a filtered leaderboard score into its exact observation.
    page.goto(base + '/rankings/?metric=gpqa&only=open')
    ranked = [r for r in cohort if r['open'] and 'gpqa' in r['runs']]
    expect(page.locator('.ranking a.meter')).to_have_count(len(ranked))
    page.locator('.ranking a.meter').first.click()
    expect(page.get_by_label('纵轴指标')).to_have_value('gpqa')
    expect(chart.get_by_role('checkbox')).to_be_checked()
    expect(chart.locator('.point-tip strong')).to_be_visible()
    button('关闭详情')
    chart.locator('.chart-stage').press('End')
    expect(chart.locator('.point-tip strong')).to_be_visible()
    chart.locator('.chart-stage').press('Escape')
    expect(chart.locator('.point-tip strong')).to_have_count(0)

    # Official deep links retain year, domain, and family, including edge years.
    page.goto(base + '/timeline/?field=text&family=Gemma')
    expect(page.get_by_label('系列', exact=True)).to_have_value('Gemma')
    page.get_by_label('年份', exact=True).select_option('2024')
    page.get_by_text('在全景图回放', exact=False).click()
    expect(page.get_by_label('筛选发布领域')).to_have_value('text')
    expected_ids = {m['id'] for m in catalog['models'] if m['family'] == 'Gemma'
                    and (m['released'] or '').startswith('2024')}
    expect(points).to_have_count(len(expected_ids))
    assert set(points.evaluate_all('xs => xs.map(x => x.dataset.id)')) == expected_ids
    chart.locator('.landmarks button').first.click()
    expect(chart.locator('.point-tip strong')).to_be_visible()
    chart.locator('.point-actions a').click()
    page.get_by_text('查看 Google 全部模型').click()
    expect(page.locator('.card').first).to_be_visible()
    expect(page.get_by_text('找到 ' + str(sum(m['brand'] == 'Google' for m in catalog['models']))
                            + ' 个模型', exact=False)).to_be_visible()

    # Two columns fit on a phone. The plot only receives common observations.
    page.goto(base + '/compare/?models=openai/gpt-5,openai/gpt-4')
    expect(page.locator('table.pair')).to_be_visible()
    assert page.locator('.scroll').first.evaluate('el => el.scrollWidth <= el.clientWidth')
    page.get_by_label('仅共同评测').check()
    assert '—' not in page.locator('tbody').inner_text()
    assert 'Epoch' in page.locator('tbody').inner_text()
    page.get_by_text('在全景图观察').click()
    expect(points).to_have_count(2)
    page.get_by_label('收起对比栏').click()
    expect(page.get_by_label('展开对比栏')).to_be_visible()
    # Cold visits, saved models and theme persistence on the static host.
    page.set_viewport_size({'width': 1366, 'height': 900})
    page.goto(base + '/models/')
    page.get_by_label('搜索模型', exact=True).fill('GPT-5')
    page.get_by_label('列表视图').click()
    expect(page.get_by_label('列表视图')).to_have_attribute('aria-pressed', 'true')
    page.get_by_label('卡片视图').click()
    detail = page.locator('.card a[href="/model/openai--gpt-5"]')
    detail.click()
    expect(page.locator('h1')).to_have_text('GPT-5')
    page.get_by_role('button', name='收藏', exact=True).click()
    expect(page.get_by_role('button', name='已收藏', exact=True)).to_be_visible()
    page.get_by_label('切换深色').click()
    page.reload()
    expect(page.get_by_label('切换浅色')).to_be_visible()
    expect(page.get_by_role('button', name='已收藏', exact=True)).to_be_visible()
    page.get_by_label('我的收藏').click()
    expect(page.locator('.card')).to_have_count(1)
    expect(detail).to_be_visible()
    page.goto(base + '/about/')
    for path in ['models.json', 'epoch.json', 'catalog.sqlite', 'epoch-history.jsonl', 'platform-history.jsonl']:
        expect(page.locator(f'main a[href="/{path}"]')).to_be_visible()
        assert page.request.get(base + '/' + path).body() == (ROOT / path).read_bytes()
    assert page.request.get(base + '/model/nonexistent/').status == 404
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

