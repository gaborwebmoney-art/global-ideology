"""Screenshot every main screen at desktop and phone size, for the "looks generic / AI-made" gate
(design/v38-visual-overhaul-proposal.md). Writes PNGs + index.html contact sheet to OUT.
usage: python3 tools/shots-gate.py [OUT] [--only desktop|phone] [--query '?tissue']
Needs playwright + chromium (GI_CHROME overrides the browser path)."""
import os, socket, subprocess, sys, time
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
CHROME = os.environ.get('GI_CHROME', '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
args = [a for a in sys.argv[1:]]
OUT = os.path.abspath(args[0]) if args and not args[0].startswith('--') else '/tmp/gi-shots'
ONLY = args[args.index('--only') + 1] if '--only' in args else None
QUERY = args[args.index('--query') + 1] if '--query' in args else ''
SIZES = {'desktop': dict(viewport={'width': 1366, 'height': 800}, device_scale_factor=1),
         'phone': dict(viewport={'width': 390, 'height': 800}, device_scale_factor=2, is_mobile=True, has_touch=True)}


def poll(page, expr, secs=60):
    end = time.time() + secs
    while time.time() < end:
        try:
            if page.evaluate(expr): return True
        except Exception:
            pass
        time.sleep(0.15)
    raise RuntimeError('timeout waiting for: ' + expr)


def close_popups(pg):
    pg.evaluate("['coachOv','howOv'].forEach(i => { const e = document.getElementById(i); if (e && !e.hidden) { const c = e.querySelector('#coachClose,#howClose'); if (c && c.offsetParent) c.click(); else e.hidden = true; } })")
    for b in ('#decA', '#coachClose', '#contPlay', '#again'):
        try:
            if pg.is_visible(b): pg.evaluate(f"document.querySelector('{b}').click()")
        except Exception:
            pass


def shoot(pg, out, name, shots):
    p = os.path.join(out, name + '.png'); pg.screenshot(path=p); shots.append(name); print('  ', name)


def run_size(p, kind, port, out):
    os.makedirs(out, exist_ok=True)
    b = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    ctx = b.new_context(locale='en-US', **SIZES[kind])
    pg = ctx.new_page(); errs = []; shots = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    base = f'http://127.0.0.1:{port}/index.html?debug' + (('&' + QUERY.lstrip('?&')) if QUERY else '')
    pg.goto(base); poll(pg, "window.__GI && !document.getElementById('authOv').hidden")
    pg.evaluate("localStorage.clear()"); pg.reload(); poll(pg, "window.__GI && !document.getElementById('authOv').hidden")
    pg.add_style_tag(content='#teleDbg{display:none!important}')
    time.sleep(0.5); shoot(pg, out, '01-sign-in', shots)
    pg.click('#authGuest'); poll(pg, "!document.getElementById('introOv').hidden"); time.sleep(0.6)
    shoot(pg, out, '02-new-game', shots)
    pg.evaluate("document.getElementById('introOv').hidden = true; window.__GI.startGame('pannonia'); window.__GI.setSpeed(0)"); time.sleep(0.8)
    shoot(pg, out, '03-coach', shots)
    close_popups(pg); time.sleep(0.4)
    shoot(pg, out, '04-board-start', shots)
    # play forward to get spread, alerts, a decision
    pg.evaluate("window.__GI.setSpeed(3)")
    got_dec = False; end = time.time() + 150
    while time.time() < end and pg.evaluate("window.__GI.S.week") < 30:
        if not got_dec and pg.is_visible('#decOv'):
            time.sleep(0.3); shoot(pg, out, '05-decision', shots); got_dec = True
        close_popups(pg); pg.evaluate("window.__GI.setSpeed(3)"); time.sleep(0.25)
    pg.evaluate("window.__GI.setSpeed(0)"); close_popups(pg); time.sleep(0.6)
    shoot(pg, out, '06-board-week30', shots)
    # dossier of a tribe
    pg.evaluate("(() => { const t = document.querySelector('#map .t-terr[data-id=\"tavaro\"]') || document.querySelector('#map .t-terr'); t.dispatchEvent(new MouseEvent('click', {bubbles: true})); })()")
    time.sleep(0.6); shoot(pg, out, '07-dossier', shots)
    try:
        if pg.is_visible('#side .side-close'): pg.click('#side .side-close')
    except Exception:
        pass
    for btn, close, name in (('#openTree', '#closeTree', '08-skills'), ('#newsBtn', '#newsClose', '09-news'),
                             ('#moreBtn', '#moreClose', '10-menu')):
        try:
            close_popups(pg)
            pg.evaluate(f"document.querySelector('{btn}').click()")
            time.sleep(0.7); shoot(pg, out, name, shots)
            pg.evaluate(f"(document.querySelector('{close}')||{{click(){{}}}}).click()")
            time.sleep(0.3)
        except Exception as e:
            print('   skip', name, e)
    def snap(open_js, name, close_js="document.querySelectorAll('.overlay').forEach(o => o.hidden = true)", wait=0.8):
        try:
            close_popups(pg); pg.evaluate(open_js); time.sleep(wait); shoot(pg, out, name, shots); pg.evaluate(close_js); time.sleep(0.3)
        except Exception as e:
            print('   skip', name, str(e)[:120])
    snap("document.getElementById('openTree').click(); setTimeout(() => document.querySelector('#tree .tile[data-b=\"eco\"]').click(), 300)", '12-skill-path', wait=1.2)
    snap("(() => { const t = document.querySelector('#map .t-terr[data-id=\"tavaro\"]'); t.dispatchEvent(new MouseEvent('click', {bubbles: true})); setTimeout(() => { const d = document.querySelector('#side .tile[data-adom=\"eco\"]'); if (d) d.click(); }, 300); })()", '13-deeds', "1", wait=1.2)
    snap("document.getElementById('moreBtn').click(); setTimeout(() => document.getElementById('setOpen').click(), 250)", '14-settings', wait=1.0)
    snap("document.getElementById('moreBtn').click(); setTimeout(() => document.getElementById('reportOpen').click(), 250)", '15-report', wait=1.0)
    snap("document.getElementById('moreBtn').click(); setTimeout(() => document.getElementById('tutOpen').click(), 250)", '16-tutorial', wait=1.4)
    snap("""(() => { const o = document.getElementById('decOv'); document.getElementById('decEyebrow').textContent = 'Decision';
        document.getElementById('decTitle').textContent = 'A mammoth wanders into the valley';
        document.getElementById('decText').textContent = 'The Moose Folk want it for a feast. The Elders want it for a carving. Whoever gets it will remember who helped.';
        document.getElementById('decA').textContent = 'Help the Moose Folk (+Trust, +Smoke)'; document.getElementById('decB').textContent = 'Give it to the Elders (-Smoke)'; o.hidden = false; })()""", '17-decision-mock')
    snap("""(() => { const o = document.getElementById('endOv'); document.getElementById('endEyebrow').textContent = 'Meet the In-Laws';
        document.getElementById('endTitle').textContent = 'Every tribe says yes.'; document.getElementById('endText').textContent = 'Sixteen tribes, one Ug. The Council never got its eighth notch.'; o.hidden = false; })()""", '18-end-mock')
    # rulebook from the menu, if present
    try:
        close_popups(pg)
        pg.evaluate("document.getElementById('moreBtn').click()"); time.sleep(0.4)
        ok = pg.evaluate("(() => { const b = [...document.querySelectorAll('#moreOv button')].find(x => /rule/i.test(x.textContent)); if (b) { b.click(); return true; } return false; })()")
        if ok: time.sleep(0.7); shoot(pg, out, '11-rulebook', shots)
    except Exception as e:
        print('   skip rulebook', e)
    b.close()
    return shots, errs


def main():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.8); rows = []
    try:
        with sync_playwright() as p:
            for kind in SIZES:
                if ONLY and kind != ONLY: continue
                print(kind)
                shots, errs = run_size(p, kind, port, os.path.join(OUT, kind))
                rows.append((kind, shots, errs))
    finally:
        srv.terminate()
    html = ['<!doctype html><meta charset="utf-8"><title>Gate shots</title><body style="background:#ddd;font:14px sans-serif">',
            '<h1>Screens for the AI-made gate</h1><ol>' + ''.join(f'<li>{t}</li>' for t in GATE) + '</ol>']
    for kind, shots, errs in rows:
        html.append(f'<h2>{kind}</h2><p>page errors: {len(errs)}</p>' + ''.join(f'<pre>{e[:300]}</pre>' for e in errs))
        w = 680 if kind == 'desktop' else 240
        html += [f'<figure style="display:inline-block;margin:6px"><img src="{kind}/{n}.png" width="{w}"><figcaption>{n}</figcaption></figure>' for n in shots]
    open(os.path.join(OUT, 'index.html'), 'w').write(''.join(html))
    print('wrote', OUT)
    if any(errs for _, _, errs in rows): sys.exit(1)


GATE = ['Chrome tells: dark slate cards, 1px border, rounded corners everywhere, cards in cards, one accent, equal tile grid',
        'Type tells: condensed display caps, tracked uppercase mono labels, IBM Plex/Inter',
        'Glyph tells: unicode stars/crosses/arrows or emoji as icons',
        'No imagery: a screen that is only text and boxes',
        'Mixed sources: assets at different resolutions, line weights, palettes',
        'Copy tells: punchy two-beat taglines (flag only)',
        '5-second test: could it be any other generated strategy dashboard?',
        'Store page first']

if __name__ == '__main__':
    main()
