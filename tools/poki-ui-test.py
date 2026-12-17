"""Poki build test (v10.38-poki). Builds nothing: run `node tools/make-web-zip.js poki` first; this serves dist/poki.
The Poki SDK is replaced by a recording mock (the real one is only served on poki.com / Poki for Developers).
Checks: only the SDK host is contacted; no account screen; loading-finished once; gameplayStart/Stop alternate, follow player
input, never fire during an ad; a commercial break when play starts or resumes from a pause; the clock and music stop during the
ad; server UI hidden; save and resume; 640x360, 836x470 and 1031x580 headers fit; the game still runs when the SDK is blocked.
usage: GI_CHROME=/usr/bin/google-chrome python3 tools/poki-ui-test.py   (exit 0 = all passed)"""
import os, socket, subprocess, sys, time
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
DIST = os.path.join(ROOT, 'dist', 'poki')
CHROME = os.environ.get('GI_CHROME', '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
SDK = 'https://game-cdn.poki.com/scripts/v2/poki-sdk.js'
MOCK = """
window.__pk = []; window.__adOn = false;
window.PokiSDK = {
  init() { __pk.push('init'); return Promise.resolve(); },
  gameLoadingFinished() { __pk.push('loaded'); },
  gameplayStart() { __pk.push(window.__adOn ? 'start!AD' : 'start'); },
  gameplayStop() { __pk.push(window.__adOn ? 'stop!AD' : 'stop'); },
  commercialBreak(onStart) {
    __pk.push('break'); window.__adOn = true; window.__adWeek = window.__GI && window.__GI.S ? window.__GI.S.week : -1;
    if (onStart) onStart();
    return new Promise(r => setTimeout(() => { window.__adEndWeek = window.__GI && window.__GI.S ? window.__GI.S.week : -1; window.__adOn = false; __pk.push('end'); r(); }, 1500));
  },
  rewardedBreak() { return Promise.resolve(false); }
};
"""
results = []


def check(name, cond, extra=''):
    results.append((name, bool(cond)))
    print(('PASS  ' if cond else 'FAIL  ') + name + ((' -- ' + str(extra)[:400]) if (extra and not cond) else ''))


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


def poll(page, expr, secs=8):
    end = time.time() + secs
    while time.time() < end:
        try:
            v = page.evaluate(expr)
            if v: return v
        except Exception:
            pass
        time.sleep(0.1)
    return None


def ev(page): return page.evaluate('window.__pk || []')


def well_formed(seq):
    """start/stop alternate and never fire between 'break' and 'end'."""
    last, ad = None, False
    for e in seq:
        if e == 'break': ad = True
        elif e == 'end': ad = False
        elif e in ('start', 'stop'):
            if ad or e == last: return False
            last = e
        elif e.endswith('!AD'): return False
    return True


def open_page(ctx, url, sdk='mock'):
    page = ctx.new_page()
    errs, hosts = [], set()
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('request', lambda r: hosts.add(urlparse(r.url).hostname))
    if sdk == 'mock': page.route(SDK, lambda route: route.fulfill(status=200, content_type='application/javascript', body=MOCK))
    else: page.route(SDK, lambda route: route.abort())
    page.goto(url)
    poll(page, "!!(window.__GI && (!document.getElementById('resumeOv').hidden || !document.getElementById('introOv').hidden || !document.getElementById('authOv').hidden))", 15)
    return page, errs, hosts


def visible(page, sel): return page.evaluate(f"(() => {{ const e = document.querySelector('{sel}'); return !!(e && e.offsetParent !== null && getComputedStyle(e).display !== 'none'); }})()")


def run(p, url):
    browser = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required'])
    ctx = browser.new_context(viewport={'width': 1031, 'height': 580})
    ctx.add_init_script("try { localStorage.setItem('gi.tips', '0'); } catch (e) {}")   # no early briefings over the buttons
    page, errs, hosts = open_page(ctx, url + '/index.html?debug')

    # 1. boot
    check('flavour: html.poki set, GI_PLATFORM poki', page.evaluate("document.documentElement.classList.contains('poki') && window.GI_PLATFORM === 'poki'"))
    check('boot: no account screen', page.evaluate("document.getElementById('authOv').hidden"))
    check('boot: briefing shown', page.evaluate("!document.getElementById('introOv').hidden"))
    check('boot: playing as device profile "Player"', page.evaluate("(window.GIAccounts.session() || {}).email === 'Player' && window.GIAccounts.kind() === 'local'"))
    check('sdk: init then loading finished, once', poll(page, "(window.__pk || []).filter(e => e === 'loaded').length === 1") and ev(page)[:2] == ['init', 'loaded'], ev(page))
    time.sleep(1.5)
    check('sdk: no gameplayStart before player input', 'start' not in ev(page), ev(page))

    # 2. hidden server UI
    for sel in ['#introRank', '.tele-note', '#acct']:
        check(f'hidden on Poki: {sel}', not visible(page, sel))

    # 3. start a game by clicking the real buttons: skip intro, choose country, pick a country on the map
    if not visible(page, '#introGo') and visible(page, '[data-pskip]'): page.click('[data-pskip]')
    page.click('#introGo')
    page.evaluate("window.__GI.startGame('pannonia')")   # same call the map click makes after the level choice
    check('start: commercial break requested', poll(page, "(window.__pk || []).includes('break')", 5), ev(page))
    check('start: music/clock held during the ad (speed 0)', page.evaluate("window.__adOn && document.querySelector('#sp0').getAttribute('aria-pressed') === 'true'"))
    check('start: gameplayStart after the ad ends', poll(page, "(() => { const e = window.__pk || []; return e.lastIndexOf('start') > e.lastIndexOf('end') && e.includes('end'); })()", 6), ev(page))
    check('start: clock did not move during the ad', page.evaluate("window.__adWeek === window.__adEndWeek"), (page.evaluate('window.__adWeek'), page.evaluate('window.__adEndWeek')))
    check('start: the game ticks after the ad', poll(page, "window.__GI.S && window.__GI.S.week >= 2", 15))

    # 4. pause with Space (player input) and resume with Space
    page.mouse.click(5, 300)
    page.keyboard.press('Space')
    check('pause: gameplayStop', poll(page, "(window.__pk || []).slice(-1)[0] === 'stop'", 3), ev(page))
    n_breaks = ev(page).count('break')
    page.keyboard.press('Space')
    check('resume: a commercial break first', poll(page, f"(window.__pk || []).filter(e => e === 'break').length === {n_breaks + 1}", 3), ev(page))
    check('resume: then gameplayStart', poll(page, "(window.__pk || []).slice(-1)[0] === 'start'", 6), ev(page))

    # 5. the menu is a pause
    page.click('#moreBtn')
    check('menu open: gameplayStop', poll(page, "(window.__pk || []).slice(-1)[0] === 'stop'", 3), ev(page))
    for sel in ['#rankOpen', '#reportOpen', '#privOpen']:
        check(f'menu: {sel} hidden', not visible(page, sel))
    page.click('#setOpen')
    for sel in ['#setAcctBtn', '#setTele', '#delAcct']:
        check(f'settings: {sel} hidden', not visible(page, sel))
    check('settings: "Clear data on this device" still there', visible(page, '#setWipe'))
    page.click('#setClose')
    if visible(page, '#menuResume'): page.click('#menuResume')
    check('menu closed: gameplayStart again', poll(page, "(window.__pk || []).slice(-1)[0] === 'start'", 6), ev(page))
    check('events well formed (alternate, none during ads)', well_formed(ev(page)), ev(page))

    # 6. tab hidden stops gameplay
    page.evaluate("Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' }); document.dispatchEvent(new Event('visibilitychange'))")
    check('tab hidden: gameplayStop', poll(page, "(window.__pk || []).slice(-1)[0] === 'stop'", 3), ev(page))
    page.evaluate("Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' }); document.dispatchEvent(new Event('visibilitychange'))")

    # 7. save and resume after reload
    page.evaluate("window.__GI.setSpeed(0, true)")
    wk = page.evaluate("window.__GI.S.week")
    page.evaluate("window.__GI.saveOnExit()")
    check('no page errors in the first session', not errs, errs)
    page.close()
    page, errs, hosts2 = open_page(ctx, url + '/index.html?debug')
    hosts |= hosts2
    check('reload: "Welcome back" offered', poll(page, "!document.getElementById('resumeOv').hidden", 8))
    check('reload: same week', f'week {wk}' in page.inner_text('#resumeText'), page.inner_text('#resumeText'))
    page.click('#resumeGo')
    time.sleep(1)
    check('reload: no gameplayStart until the player resumes', 'start' not in ev(page), ev(page))
    page.click('#sp1')
    check('reload: unpause -> break -> start', poll(page, "(() => { const e = window.__pk || []; return e.includes('break') && e.slice(-1)[0] === 'start'; })()", 6), ev(page))
    check('no page errors after reload', not errs, errs)
    check('network: only the Poki SDK host besides this page', hosts <= {'127.0.0.1', 'game-cdn.poki.com'}, hosts)
    page.close()

    # 8. Poki sizes: header fits
    for w, h in [(640, 360), (836, 470), (1031, 580)]:
        c2 = browser.new_context(viewport={'width': w, 'height': h})
        pg, e2, _ = open_page(c2, url + '/index.html?debug')
        pg.evaluate("document.getElementById('introOv').hidden = true; window.__GI.startGame('pannonia')")
        poll(pg, "(window.__pk || []).slice(-1)[0] === 'start'", 6)
        bad = pg.evaluate(f"""[...document.querySelectorAll('header.bar button, header.bar .readout')].filter(e => e.offsetParent !== null)
            .map(e => [e.id || e.className, e.getBoundingClientRect()]).filter(([, r]) => r.right > {w} + 0.5 || r.bottom > {h} || r.left < -0.5).map(([n, r]) => n + ':' + Math.round(r.right) + 'x' + Math.round(r.bottom))""")
        check(f'{w}x{h}: header controls inside the frame', not bad, bad)
        hb = pg.evaluate("document.querySelector('header.bar').getBoundingClientRect().height")
        check(f'{w}x{h}: header is one compact row (<= 64px)', hb <= 64, hb)
        pg.screenshot(path=f'/tmp/poki-{w}x{h}.png')
        check(f'{w}x{h}: no page errors', not e2, e2)
        c2.close()

    # 9. SDK blocked (ad blocker): the game still starts and runs
    c3 = browser.new_context(viewport={'width': 1031, 'height': 580})
    pg, e3, _ = open_page(c3, url + '/index.html?debug', sdk='blocked')
    check('adblock: briefing shown', pg.evaluate("!document.getElementById('introOv').hidden"))
    pg.evaluate("document.getElementById('introOv').hidden = true; window.__GI.startGame('pannonia')")
    check('adblock: game runs', poll(pg, "window.__GI.S && window.__GI.S.week >= 2", 15))
    check('adblock: no page errors', not e3, e3)
    c3.close()
    browser.close()


def main():
    if not os.path.isfile(os.path.join(DIST, 'index.html')): sys.exit('run: node tools/make-web-zip.js poki')
    port = free_port()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=DIST, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(0.6)
        with sync_playwright() as p: run(p, f'http://127.0.0.1:{port}')
    finally:
        srv.terminate()
    bad = [n for n, ok in results if not ok]
    print(f'\n{len(results) - len(bad)}/{len(results)} passed')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
