from pathlib import Path
Path('offline-previews').mkdir(exist_ok=True)
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome",headless=True)
    page=browser.new_page(viewport={'width':1400,'height':880})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(Path('Dashboard.html').resolve().as_uri())
    for i,n in enumerate(['overview','sites','trends','quality']):
        page.locator('button').nth(i).click(timeout=3000)
        print(n,page.locator('h1').inner_text(),page.locator('.cards').inner_text()[:100])
        page.screenshot(path='offline-previews/'+n+'.png',full_page=True)
        if i<3:
            for yr in ['2024','2025','']:
                page.locator('select').select_option(yr)
                assert 'NaN' not in page.locator('main').inner_text()
    assert not errors,errors
    browser.close()
