#!/usr/bin/env python3
"""Bouwt de one-page-site van verwimp.be in de map site/.

Gebruik:  python3 build.py
Geen extra packages nodig.
"""
import datetime as dt
import hashlib
import html
import json
import re
import shutil
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / 'content'
SRC = ROOT / 'src'
STATIC = ROOT / 'static'
OUT = ROOT / 'site'

CFG = json.loads((ROOT / 'config.json').read_text(encoding='utf-8'))
B = CFG['bedrijf']
TODAY = dt.date.today()
IMG_EXT = ('.jpg', '.jpeg', '.png', '.gif', '.webp')
DAGEN = ['maandag', 'dinsdag', 'woensdag', 'donderdag', 'vrijdag', 'zaterdag', 'zondag']
MAANDEN = ['januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus', 'september',
           'oktober', 'november', 'december']

warnings = []
esc = html.escape
ASSET_VERSIONS = {}


# ---------------------------------------------------------------- hulpfuncties

def read_content(path: Path):
    """Leest een inhoudsbestand: kop (key: value) + HTML."""
    text = path.read_text(encoding='utf-8')
    m = re.match(r'\s*<!--(.*?)-->\s*', text, re.S)
    meta = {}
    if m:
        for line in m.group(1).strip().splitlines():
            if ':' in line:
                k, v = line.split(':', 1)
                meta[k.strip()] = v.strip()
        text = text[m.end():]
    return meta, text.strip()


def image_size(path: Path):
    """Breedte en hoogte van een JPEG/PNG/GIF, zonder Pillow."""
    data = path.read_bytes()
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return struct.unpack('>II', data[16:24])
    if data[:6] in (b'GIF87a', b'GIF89a'):
        return struct.unpack('<HH', data[6:10])
    if data[:2] == b'\xff\xd8':
        i = 2
        while i < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h, w = struct.unpack('>HH', data[i + 5:i + 9])
                return w, h
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            i += 2 + struct.unpack('>H', data[i + 2:i + 4])[0]
    return None


def photos(rel):
    d = STATIC / 'fotos' / rel
    if not d.is_dir():
        warnings.append(f'fotomap ontbreekt: static/fotos/{rel}')
        return []
    return sorted(f for f in d.iterdir() if f.is_file() and f.suffix.lower() in IMG_EXT)


def img(f: Path, alt, eager=False, extra=''):
    """<img> met breedte en hoogte (tegen verspringen tijdens het laden)."""
    src, size = '/' + f.relative_to(STATIC).as_posix(), image_size(f)
    wh = f' width="{size[0]}" height="{size[1]}"' if size else ''
    load = ' fetchpriority="high"' if eager else ' decoding="async"'
    return f'<img src="{src}"{wh}{load}{extra} alt="{esc(alt)}">'


def datum(d: dt.date, dag=True):
    t = f'{d.day} {MAANDEN[d.month - 1]} {d.year}'
    return f'{DAGEN[d.weekday()]} {t}' if dag else t


def tijd(t):
    h, m = t.split(':')
    return f'{int(h)}.{m}'


def asset(path):
    return f'{path}?v={ASSET_VERSIONS.get(path, "0")}'


# ---------------------------------------------------------------- openingsuren en sluitingen

def pasen(jaar):
    """Paaszondag (Gregoriaanse kalender, anonieme methode)."""
    a, b, c = jaar % 19, jaar // 100, jaar % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    maand = (h + l - 7 * m + 114) // 31
    dag = (h + l - 7 * m + 114) % 31 + 1
    return dt.date(jaar, maand, dag)


def feestdagen(jaar):
    """Belgische wettelijke feestdagen: {datum: naam}."""
    p = pasen(jaar)
    return {
        dt.date(jaar, 1, 1): 'Nieuwjaar', p + dt.timedelta(days=1): 'Paasmaandag', dt.date(jaar, 5, 1): 'Dag van de Arbeid',
        p + dt.timedelta(days=39): 'Hemelvaart', p + dt.timedelta(days=50): 'Pinkstermaandag',
        dt.date(jaar, 7, 21): 'Nationale feestdag', dt.date(jaar, 8, 15): 'O.L.V.-Hemelvaart',
        dt.date(jaar, 11, 1): 'Allerheiligen', dt.date(jaar, 11, 11): 'Wapenstilstand', dt.date(jaar, 12, 25): 'Kerstmis',
    }


def feestdag(d: dt.date):
    if not CFG.get('feestdagen') or d.isoformat() in CFG.get('openOpFeestdag', []):
        return None
    return feestdagen(d.year).get(d)


def gesloten_op(d: dt.date):
    for s in CFG.get('sluitingen', []):
        if dt.date.fromisoformat(s['van']) <= d <= dt.date.fromisoformat(s['tot']):
            return True
    return bool(feestdag(d)) or not CFG['openingsuren'][d.weekday()]['uren']


def uren_tabel(compact=False):
    rows = []
    for d in CFG['openingsuren']:
        if d['uren']:
            uren = ' en '.join(f'{tijd(a)}–{tijd(b)}' for a, b in d['uren'])
            rows.append(f'<tr><th scope="row">{d["dag"]}</th><td>{uren}</td></tr>')
        else:
            rows.append(f'<tr class="closed"><th scope="row">{d["dag"]}</th><td>gesloten</td></tr>')
    cls = 'hours hours--compact' if compact else 'hours'
    return f'<table class="{cls}"><caption class="sr-only">Openingsuren</caption><tbody>{"".join(rows)}</tbody></table>'


def status_badge():
    data = {'uren': [d['uren'] for d in CFG['openingsuren']], 'sluitingen': CFG.get('sluitingen', []),
            'feestdagen': bool(CFG.get('feestdagen')), 'openOpFeestdag': CFG.get('openOpFeestdag', [])}
    j = esc(json.dumps(data, separators=(',', ':')), quote=True)
    return (f'<p class="status" data-hours="{j}" hidden><span class="status__dot"></span>'
            f'<span class="status__text"></span></p>')


ICOON_KALENDER = ('<svg class="closure__icon" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" '
                  'd="M7 2h2v2h6V2h2v2h3a1 1 0 0 1 1 1v15a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1h3V2Zm12 '
                  '8H5v9h14v-9ZM5 8h14V6H5v2Zm2.5 4.5 1.4-1.4L11 13.2l4.1-4.1 1.4 1.4-5.5 5.5-3.5-3.5Z"/></svg>')


def sluitingen():
    """Sluitingen die binnenkort beginnen of nog lopen. site.js verbergt ze na de einddatum."""
    out = []
    vooraf = dt.timedelta(days=CFG.get('sluitingVooraf', 60))
    for s in CFG.get('sluitingen', []):
        van, tot = dt.date.fromisoformat(s['van']), dt.date.fromisoformat(s['tot'])
        if tot < TODAY or van - vooraf > TODAY:
            continue
        weer = tot + dt.timedelta(days=1)
        while gesloten_op(weer) and (weer - tot).days < 30:
            weer += dt.timedelta(days=1)
        periode = (f'van {datum(van)}<br>tot en met {datum(tot)}' if van != tot else f'op {datum(van)}')
        out.append(f'''<section class="closure" data-tot="{s["tot"]}" aria-label="{esc(s["titel"])}">
  {ICOON_KALENDER}
  <div>
    <h2 class="closure__title">{esc(s["titel"])}</h2>
    <p class="closure__when">Wij zijn gesloten {periode}.</p>
    <p class="closure__back">Vanaf {datum(weer)} staan we weer voor u klaar.</p>
  </div>
</section>''')
    return ''.join(out)


# ---------------------------------------------------------------- blokken van de pagina

def afdeling(path: Path, i: int):
    meta, body = read_content(path)
    titel, anker = meta['titel'], meta['anker']
    fs = photos(meta['fotos'])
    hoofd = STATIC / 'fotos' / meta['fotos'] / meta['hoofdfoto'] if meta.get('hoofdfoto') else (fs[0] if fs else None)
    if hoofd and not hoofd.exists():
        warnings.append(f'{path.name}: hoofdfoto {meta["hoofdfoto"]} ontbreekt')
        hoofd = fs[0] if fs else None
    fig = ''
    if hoofd:
        rest = [f for f in fs if f != hoofd]
        links = ''.join(f'<a class="glightbox" data-gallery="{anker}" href="/{f.relative_to(STATIC).as_posix()}" '
                        f'aria-label="{esc(titel)}, foto {n + 2}" hidden></a>' for n, f in enumerate(rest))
        meer = (f'<a class="dept__more" href="/{hoofd.relative_to(STATIC).as_posix()}" data-open="{anker}">'
                f'Bekijk alle {len(fs)} foto\'s</a>') if len(fs) > 1 else ''
        fig = (f'<figure class="dept__photo"><a class="glightbox" data-gallery="{anker}" '
               f'href="/{hoofd.relative_to(STATIC).as_posix()}">'
               f'{img(hoofd, f"{titel} van Doe Het Zelf Verwimp")}</a>{links}'
               f'<figcaption>{meer}</figcaption></figure>')
    cls = 'dept dept--flip' if i % 2 else 'dept'
    return (f'<section class="{cls}" id="{anker}" aria-labelledby="{anker}-titel"><div class="wrap dept__grid">'
            f'{fig}<div class="dept__text prose"><h2 id="{anker}-titel">{esc(titel)}</h2>{body}</div>'
            f'</div></section>')


def promoties():
    p = CONTENT / 'promoties.html'
    if not p.exists():
        return ''
    meta, body = read_content(p)
    tot = meta.get('tot')
    if tot and dt.date.fromisoformat(tot) < TODAY:
        warnings.append(f'promoties verlopen op {tot}: blok niet getoond')
        return ''
    attr = f' data-tot="{tot}"' if tot else ''
    return (f'<section class="promos" id="promoties"{attr} aria-labelledby="promoties-titel"><div class="wrap">'
            f'<h2 id="promoties-titel">{esc(meta.get("titel", "Promoties"))}</h2>{body}</div></section>')


def vacature():
    if not CFG.get('vacature'):
        return ''
    meta, body = read_content(CONTENT / 'vacature.html')
    return (f'<section class="vacancy" id="vacature"><div class="wrap prose">'
            f'<h2>{esc(meta.get("titel", "Vacature"))}</h2>{body}</div></section>')


def contact():
    meta, body = read_content(CONTENT / 'bereikbaarheid.html')
    fs = photos(meta['fotos']) if meta.get('fotos') else []
    park = STATIC / 'fotos/algemeen/parking.jpg'
    return f'''<section class="visit" id="contact" aria-labelledby="contact-titel">
  <div class="wrap visit__grid">
    <div class="visit__hours">
      <h2 id="contact-titel">Openingsuren</h2>
      {status_badge()}
      {uren_tabel()}
      <p class="hours-note" hidden></p>
    </div>
    <div class="visit__address">
      <h2>Adres en contact</h2>
      <address><strong>{esc(B["naam"])}</strong><br>{esc(B["straat"])}<br>{esc(B["gemeente"])}</address>
      <ul class="contact-links">
        <li><a href="tel:{B["telefoonLink"]}">{esc(B["telefoon"])}</a></li>
        <li><a href="mailto:{B["email"]}">{esc(B["email"])}</a></li>
      </ul>
      <p class="visit__buttons">
        <a class="button" href="{esc(B["route"])}" rel="noopener" target="_blank">Route in Google Maps</a>
        <a class="button button--ghost" href="/documenten/bestelbon.pdf" target="_blank" rel="noopener">Bestelbon (pdf)<span class="sr-only">, opent in een nieuw venster</span></a>
      </p>
    </div>
    <div class="visit__access">
      <h2>Bereikbaarheid</h2>
      {body}
      {img(park, "De ruime parking van Doe Het Zelf Verwimp") if park.exists() else ""}
    </div>
  </div>
</section>'''


# ---------------------------------------------------------------- pagina's

LAYOUT = (SRC / 'layout.html').read_text(encoding='utf-8')


def render(dest: Path, title, description, main, body_class='', promo_link=''):
    robots = '<meta name="robots" content="noindex">' if CFG.get('noindex') else ''
    repl = {
        'title': esc(title), 'description': esc(description or ''), 'canonical': CFG['domein'] + '/',
        'og_image': CFG['domein'] + '/og.jpg', 'robots': robots,
        'css': asset('/assets/css/site.css'), 'js': asset('/assets/js/site.js'), 'jsflag': asset('/assets/js/js.js'),
        'lightbox_css': asset('/assets/vendor/glightbox/glightbox.min.css'),
        'lightbox_js': asset('/assets/vendor/glightbox/glightbox.min.js'),
        'main': main, 'body_class': body_class, 'promo_link': promo_link, 'footer_hours': uren_tabel(compact=True),
        'naam': esc(B['naam']), 'straat': esc(B['straat']), 'gemeente': esc(B['gemeente']),
        'telefoon': esc(B['telefoon']), 'telefoonLink': B['telefoonLink'], 'email': esc(B['email']),
        'jaar': str(TODAY.year), 'ondernemingsnummer': esc(B['ondernemingsnummer']),
    }
    page = LAYOUT
    for k, v in repl.items():
        page = page.replace('{{' + k + '}}', v)
    left = re.findall(r'\{\{\w+\}\}', page)
    if left:
        warnings.append(f'{dest.name}: onbekende placeholder ' + ', '.join(left))
    dest.write_text(page, encoding='utf-8')


def build_home():
    meta, lead = read_content(CONTENT / 'home.html')
    hero = STATIC / 'fotos/algemeen/winkel-breed.jpg'
    afd = ''.join(afdeling(p, i) for i, p in enumerate(sorted((CONTENT / 'afdelingen').glob('*.html'))))
    main = f'''
<section class="hero">
  {img(hero, "De winkel van Doe Het Zelf Verwimp op de industriezone Wolfstee, ’s avonds verlicht", eager=True, extra=' class="hero__img"')}
  <div class="hero__frame" aria-hidden="true"></div>
  <div class="wrap hero__content">
    <h1 class="hero__title"><span>Doe het zelf</span> <span>Houthandel</span> <span>Zagerij</span></h1>
    <p class="hero__place">Industriezone Wolfstee, Herentals</p>
    {status_badge()}
  </div>
</section>
<div class="wrap closures">{sluitingen()}</div>
<div class="wrap intro">{lead}</div>
{afd}
{promoties()}
{vacature()}
{contact()}'''
    # link "Promoties" bovenaan alleen als het blok er staat; site.js haalt hem weg na de einddatum
    promo_link = ('<li class="header-links__promo"><a href="#promoties">Promoties</a></li>'
                  if 'id="promoties"' in main else '')
    render(OUT / 'index.html', meta['title'], meta.get('description'), main, body_class='home',
           promo_link=promo_link)


def build_404():
    meta, body = read_content(CONTENT / '404.html')
    promo = CONTENT / 'promoties.html'
    actief = promo.exists() and dt.date.fromisoformat(read_content(promo)[0].get('tot', '9999-12-31')) >= TODAY
    promo_link = '<li class="header-links__promo"><a href="/#promoties">Promoties</a></li>' if actief else ''
    render(OUT / '404.html', meta['title'] + ' | DHZ Verwimp', '', f'<div class="wrap notfound">{body}</div>',
           promo_link=promo_link)


LEGACY_NAMEN = ('Default.aspx', 'default.aspx')  # paden zijn hoofdlettergevoelig bij Cloudflare


def build_legacy():
    """Oude adressen (Default.aspx?WPID=…) → het juiste blok op de pagina."""
    mapping = (SRC / 'oude-adressen.json').read_text(encoding='utf-8')
    data = esc(json.dumps(json.loads(mapping), separators=(',', ':')))
    page = f'''<!doctype html>
<html lang="nl-BE"><head><meta charset="utf-8"><meta name="robots" content="noindex">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Doorsturen… | DHZ Verwimp</title>
<script src="{asset('/assets/js/legacy.js')}"></script></head>
<body><div id="legacy" data-map="{data}"></div>
<p>Deze pagina is verhuisd. <a href="/">Ga naar de website van Doe Het Zelf Verwimp</a>.</p></body></html>'''
    for naam in LEGACY_NAMEN:
        (OUT / naam).write_text(page, encoding='utf-8')


def cloudflare_config():
    """_headers en _redirects voor Cloudflare (Workers static assets)."""
    csp = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; "
           "font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; "
           "form-action 'none'; object-src 'none'")
    alle = [
        f'Content-Security-Policy: {csp}',
        'X-Content-Type-Options: nosniff',
        'X-Frame-Options: DENY',
        'Referrer-Policy: strict-origin-when-cross-origin',
        'Permissions-Policy: camera=(), microphone=(), geolocation=()',
        'Strict-Transport-Security: max-age=31536000',
    ]
    if CFG.get('noindex'):
        alle.append('X-Robots-Tag: noindex, nofollow')
    regels = ['/*'] + [f'  {h}' for h in alle] + ['']
    for pad in ('/assets/*', '/fotos/*'):
        regels += [pad, '  Cache-Control: public, max-age=604800', '']
    # oude adressen: Default.aspx is een HTML-bestand dat naar het juiste blok doorstuurt
    for naam in LEGACY_NAMEN:
        regels += [f'/{naam}', '  Content-Type: text/html; charset=utf-8', '  Cache-Control: no-cache', '']
    (OUT / '_headers').write_text('\n'.join(regels), encoding='utf-8')

    redirects = [
        '/UserFiles/File/PDF/Bestelbon.pdf /documenten/bestelbon.pdf 301',
        '/UserFiles/file/PDF/Bestelbon.pdf /documenten/bestelbon.pdf 301',
        '/userfiles/file/pdf/bestelbon.pdf /documenten/bestelbon.pdf 301',
    ]
    (OUT / '_redirects').write_text('\n'.join(redirects) + '\n', encoding='utf-8')


def sitemap_robots():
    (OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                     '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                     f'<url><loc>{CFG["domein"]}/</loc></url></urlset>\n', encoding='utf-8')
    robots = ('User-agent: *\nDisallow: /\n' if CFG.get('noindex')
              else f'User-agent: *\nAllow: /\nSitemap: {CFG["domein"]}/sitemap.xml\n')
    (OUT / 'robots.txt').write_text(robots, encoding='utf-8')


def copy_assets():
    shutil.copytree(STATIC, OUT, dirs_exist_ok=True)
    shutil.copytree(SRC / 'assets', OUT / 'assets', dirs_exist_ok=True)
    for f in (SRC / 'assets').rglob('*'):
        if f.suffix in ('.css', '.js'):
            ASSET_VERSIONS['/' + f.relative_to(SRC).as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()[:10]


def check_links():
    for page in list(OUT.glob('*.html')) + [OUT / n for n in LEGACY_NAMEN]:
        text = page.read_text(encoding='utf-8')
        for url in re.findall(r'(?:href|src)="(/[^"#?]*)', text):
            target = OUT / url.lstrip('/')
            if url.endswith('/'):
                target = target / 'index.html'
            if not target.exists():
                warnings.append(f'{page.name}: verwijzing naar ontbrekend {url}')
        ids = set(re.findall(r'id="([^"]+)"', text))
        for anchor in re.findall(r'href="#([^"]+)"', text):
            if anchor not in ids:
                warnings.append(f'{page.name}: anker #{anchor} bestaat niet')


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    copy_assets()
    build_home()
    build_404()
    build_legacy()
    cloudflare_config()
    sitemap_robots()
    check_links()
    print('site/ gebouwd')
    for w in warnings:
        print('LET OP:', w)
    return 0


if __name__ == '__main__':
    sys.exit(main())
