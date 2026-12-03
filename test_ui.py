import subprocess, sys, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
proc=subprocess.Popen([sys.executable,str(ROOT/'preview.py'),'8871'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        try: urllib.request.urlopen('http://127.0.0.1:8871/',timeout=1).close();break
        except OSError: time.sleep(.1)
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1440,'height':900},device_scale_factor=1)
        errors=[]; page.on('pageerror',lambda e:errors.append(str(e)))
        cdp=page.context.new_cdp_session(page);cdp.send('Performance.enable')
        def solve_bridge(command, payload):
            assert command=='solve'
            import json
            req=urllib.request.Request('http://127.0.0.1:8871/api/solve',data=json.dumps(payload['request']).encode(),headers={'Content-Type':'application/json'})
            with urllib.request.urlopen(req,timeout=80) as resp: return json.load(resp)
        page.expose_function('solve_bridge',solve_bridge)
        html=(ROOT/'ui/index.html').read_text()
        html=html.replace('<link rel="stylesheet" href="style.css">','<style>'+(ROOT/'ui/style.css').read_text()+'</style>')
        html=html.replace('<script defer src="data.js"></script><script defer src="portraits.js"></script><script defer src="app.js"></script>','')
        html=html.replace('</body>','<script>window.__TAURI__={core:{invoke:(cmd,payload)=>window.solve_bridge(cmd,payload)}};</script><script>'+(ROOT/'ui/data.js').read_text()+'</script><script>window.TFT_PORTRAITS=Object.fromEntries(Object.keys(window.TFT_DATA.units).map(n=>[n,"data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII="]));</script><script>'+(ROOT/'ui/app.js').read_text()+'</script></body>')
        page.set_content(html)
        assert page.locator('#jazz-mode').input_value()=='prefer'
        page.locator('#jazz-mode').select_option('require')
        page.locator('#pick-carry').click(); assert page.locator('#catalog img').count()==94; page.locator('#search').fill('ve si'); assert page.locator('#catalog button').count()>0; assert 'Vệ Sĩ' in page.locator('#catalog').inner_text(); assert 'Bodyguard' not in page.locator('#catalog').inner_text(); page.locator('#search').fill('Zeri'); assert page.locator('#catalog button').count()==1
        page.wait_for_function("document.querySelector('#catalog img').naturalWidth > 0")
        page.locator('#catalog button').click();assert 'Zeri' in page.locator('#pick-carry').inner_text()
        page.locator('#pick-tank').click();page.locator('#search').fill('Rell');page.locator('#catalog button').click()
        before=page.locator('#solve').bounding_box();page.locator('#solve').click();page.wait_for_function("document.querySelector('#metric-traits').textContent==='10'",timeout=60000)
        assert page.locator('#board .unit').count()==9
        assert page.locator('#traits .trait-row').count()==10
        assert 'Jazz' in page.locator('#traits').inner_text()
        assert 'Jazz' in page.locator('#results-tabs button').first.inner_text()
        assert 'Tốc Kích' in page.locator('#traits').inner_text()
        assert 'Swiftstriker' not in page.locator('#traits').inner_text()
        assert page.locator('#emblems select[aria-label="Loại ấn 1"] option:checked').inner_text()=='Ấn Hitmaker'
        assert 'Hitmaker' in page.locator('#assignments').inner_text()
        assert page.locator('#results-tabs button').count()==3
        assert page.locator('#metric-smeech').inner_text()=='Đủ mốc'
        assert before==page.locator('#solve').bounding_box(), 'solve button layout shifted'
        assert page.locator('#board .unit img').count()==9
        assert page.locator('#assignments img').count()>=1
        assert page.locator('#traits .trait-members img').count()>=10
        page.locator('#results-tabs button').nth(1).click();assert page.locator('#board .unit').count()==9
        page.locator('#pick-unlocked').click();page.locator('#search').fill('Smeech');page.locator('#catalog button').click();page.locator('#done-picker').click()
        page.locator('#pick-required').click();page.locator('#search').fill('Smeech');page.locator('#catalog button').click();page.locator('#done-picker').click()
        page.locator('#add-emblem').click();page.locator('#emblems select[aria-label="Loại ấn 2"]').select_option('Manager')
        page.locator('#solve').click();page.wait_for_function("document.querySelector('#metric-smeech').textContent==='Đã có'",timeout=60000)
        assert 'Smeech' in page.locator('#board').inner_text();assert 'Quản Lý' in page.locator('#assignments').inner_text()
        page.locator('#reset').click();assert page.locator('#metric-traits').inner_text()=='—'
        assert page.locator('#jazz-mode').input_value()=='prefer'
        page.set_viewport_size({'width':800,'height':700});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors, errors
        print('PASS: 94 avatar elements, loaded test image, board and trait portraits, search, select carry/tank, real solve, 10 traits, Smeech unlock, 3 alternatives, no solve-button shift, unlocked/required Smeech, add emblem, reset, responsive overflow, no JS errors.')
        print('CDP Performance metrics:',len(cdp.send('Performance.getMetrics')['metrics']))
        browser.close()
finally: proc.terminate();proc.wait(timeout=10)
