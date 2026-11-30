"""Put the painted-tissue theme into index.html (idempotent).
- tools/tissue/theme.css -> <style id="tissueCss"> right after the main stylesheet
- <html> gets class="tissue"
- the map picture: TERRAIN.img -> art/tissue/map/world.webp (the old picture stays in terrain/map.webp)
usage: python3 tools/tissue/inject.py   (no inline <script> changes, so no CSP rehash needed)"""
import os, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
P = os.path.join(ROOT, 'index.html')
s = open(P).read()
css = open(os.path.join(ROOT, 'tools', 'tissue', 'theme.css')).read()
block = '<style id="tissueCss">\n' + css + '</style>\n'
if '<style id="tissueCss">' in s:
    s = re.sub(r'<style id="tissueCss">[\s\S]*?</style>\n', lambda m: block, s, count=1)
else:
    i = s.index('</style>') + len('</style>\n')
    s = s[:i] + block + s[i:]
m = re.search(r'<html([^>]*)>', s)
tag = m.group(0)
if 'tissue' not in tag:
    new = tag.replace('<html', '<html class="tissue"', 1) if 'class=' not in tag else re.sub(r'class="([^"]*)"', r'class="\1 tissue"', tag)
    s = s.replace(tag, new, 1)
s = re.sub(r'("h":596,)"img":"data:image/webp;base64,[A-Za-z0-9+/=]+"', r'\1"ipad":160,"img":"art/tissue/map/world.webp"', s, count=1)
open(P, 'w').write(s)
print('tissue theme injected; map ->', re.search(r'"h":596,(?:"ipad":\d+,)?"img":"([^"]{0,40})', s).group(1))
