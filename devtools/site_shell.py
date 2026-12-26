"""The menu, the footer and the menu's style every deckyhub.com page shares.

Pages hold placeholders instead of their own copies: `<!-- site-nav: plugins -->` (the name says
which menu entry is the current page), `<!-- site-footer -->` and, inside a <style> block,
`/* site-nav-style */`. build-site.py and plugin_pages.py fill them in with apply().
"""

import re

SITE = "https://deckyhub.com/"
REPO = "https://github.com/mazillka/deckyhub-plugin"

# key, label, address
LINKS = [
    ("home", "Home", SITE),
    ("plugins", "Plugins", SITE + "plugins/"),
    ("paired-devices", "Paired devices", SITE + "paired-devices/"),
    ("install", "Install", SITE + "#install"),
    ("releases", "Release notes", SITE + "releases.html"),
    ("help", "Help", SITE + "help.html"),
    ("about", "About", SITE + "about.html"),
    ("contribute", "Contribute", SITE + "contribute/"),
    ("support", "Support", SITE + "about.html#support"),
]

# The same menu in Ukrainian for deckyhub.com/uk/. Plugin pages and release notes stay English.
LINKS_UK = [
    ("home", "Головна", SITE + "uk/"),
    ("plugins", "Плагіни", SITE + "plugins/"),
    ("paired-devices", "Сполучені пристрої", SITE + "uk/paired-devices/"),
    ("install", "Встановлення", SITE + "uk/#install"),
    ("releases", "Нотатки до релізів", SITE + "releases.html"),
    ("help", "Довідка", SITE + "uk/help.html"),
    ("about", "Про проєкт", SITE + "uk/about.html"),
    ("contribute", "Долучитися", SITE + "uk/contribute/"),
    ("support", "Підтримати", SITE + "uk/about.html#support"),
]

NAV_STYLE = """nav.site-nav{position:sticky;top:0;z-index:5;background:rgba(16,21,31,.94);backdrop-filter:blur(8px);border-bottom:1px solid #2e405a}
nav.site-nav .site-nav-inner{max-width:1100px;margin:auto;padding:0 20px;display:flex;align-items:center;gap:24px;min-height:56px}
nav.site-nav .site-brand{flex:none;color:#eef4ff;font-weight:700;text-decoration:none}
nav.site-nav .site-links{display:flex;flex-wrap:wrap;justify-content:flex-end;column-gap:20px;align-items:center;white-space:nowrap;margin-left:auto}
nav.site-nav .site-links a{color:#b6c3d4;text-decoration:none;font-size:.95rem;padding:16px 0}
nav.site-nav .site-links a:hover,nav.site-nav .site-links a[aria-current=page]{color:#fff}
nav.site-nav a:focus-visible{outline:2px solid #4b9cf0;outline-offset:3px}
/* Where the links need a second row (the Ukrainian ones sooner), the menu is too tall to keep stuck to the top: it would cover headings jumped to. */
@media(max-width:980px){nav.site-nav{position:static}}
@media(max-width:1140px){html:lang(uk) nav.site-nav{position:static}}
/* The Ukrainian links are longer: more room and less space between them keep them on one row. */
html:lang(uk) nav.site-nav .site-nav-inner{max-width:1240px}html:lang(uk) nav.site-nav .site-links{column-gap:16px}
@media(max-width:640px){nav.site-nav .site-nav-inner{padding:6px 16px;flex-direction:column;align-items:flex-start;gap:0}nav.site-nav .site-links{justify-content:flex-start;margin-left:0;column-gap:16px}nav.site-nav .site-links a{padding:10px 0}}
/* A short screen (the Steam Deck's browser is about 914x520, a phone held sideways less) needs the room for reading: the menu scrolls away. */
@media(max-height:600px){nav.site-nav{position:static}}
.skip{position:absolute;left:-9999px;top:8px;z-index:20;background:#fff;color:#10151f;padding:8px 14px;border-radius:6px;font-weight:600;text-decoration:none}.skip:focus{left:8px}
footer a{display:inline-block;padding:4px 0}"""

# The site's animations: CSS only (no script to download or run), and all of it off when the
# system asks for less motion. Nothing is hidden where a browser lacks a feature.
MOTION_STYLE = """@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media screen and (prefers-reduced-motion:no-preference){
/* Pages cross-fade into each other; the menu stays put. */
@view-transition{navigation:auto}
nav.site-nav{view-transition-name:site-nav}
/* Movement only, no fading: text keeps full contrast even before it is scrolled to, and the hero counts as painted. */
@keyframes site-rise{from{transform:translateY(32px) scale(.97)}to{transform:none}}
header>.wrap>*{animation:site-rise .6s cubic-bezier(.2,.8,.2,1) both}
header>.wrap>:nth-child(2){animation-delay:.07s}header>.wrap>:nth-child(3){animation-delay:.14s}
header>.wrap>:nth-child(4){animation-delay:.2s}header>.wrap>:nth-child(n+5){animation-delay:.26s}
/* Sections rise in as they scroll into view. */
@supports (animation-timeline:view()){
section h2,.card,.promo,figure,ol.steps>li,details{animation:site-rise linear both;animation-timeline:view();animation-range:entry 0% entry 80%}
.promo figure{animation:none}
}
details[open]>:not(summary){animation:site-rise .25s ease both}
/* Hover moves with `translate`, which the scroll animation's `transform` doesn't override. */
.btn,.card,a.app,.list a,.chips button{transition:translate .18s ease,scale .12s ease,box-shadow .18s ease,border-color .18s ease,background-color .18s ease}
.btn:active,.chips button:active{scale:.97}
@media(hover:hover){
.btn:hover,a.app:hover,.list a:hover{translate:0 -2px}
.card:hover{translate:0 -4px;border-color:#4b9cf0;box-shadow:0 12px 28px rgba(0,0,0,.35)}
}
nav.site-nav .site-links a{background:linear-gradient(#4b9cf0,#4b9cf0) 0 calc(100% - 8px)/0 2px no-repeat;transition:background-size .2s ease,color .2s ease}
nav.site-nav .site-links a:hover,nav.site-nav .site-links a:focus-visible,nav.site-nav .site-links a[aria-current=page]{background-size:100% 2px}
}"""

# Touch and controller use. The Steam Deck's browser is a 1280x800 touch screen with D-pad and trackpads, so: tap
# targets of 48px wherever a screen can be touched, a focus ring that always shows, bigger text at that size, and
# nothing that needs hover (the pages' hover rules only restyle). CSS only; the a11y check runs at this size too.
DECK_STYLE = """a:focus-visible,button:focus-visible,summary:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #4b9cf0;outline-offset:3px}
@media(any-pointer:coarse){
nav.site-nav .site-links{column-gap:24px}
nav.site-nav .site-brand{display:inline-flex;align-items:center;min-height:48px}
.btn,.chips button,details>summary,input[type=search],button.copy,footer a{min-height:48px}
.btn,.chips button{padding-left:20px;padding-right:20px}.chips{gap:10px}
.app,.list a{padding:16px 18px}
}
@media(min-width:900px) and (max-width:1400px) and (max-height:900px){
html{font-size:112.5%}
body .wrap,nav.site-nav .site-nav-inner{max-width:1240px}
nav.site-nav{position:static}
body .catalog{grid-template-columns:repeat(3,minmax(0,1fr))}
body .list{grid-template-columns:repeat(2,minmax(0,1fr))}
}"""

FOOTER = (
    '<footer><div class="wrap">\n'
    f'<div>DeckyHub is open source under GPL-3.0-or-later · <a href="{REPO}">Source</a> · <a href="{SITE}releases.html">Release notes</a> · '
    f'<a href="{SITE}press">Press</a> · <a href="{REPO}/issues">Report an issue</a> · <a href="{REPO}/releases.atom">Releases feed</a> · <a href="{SITE}about.html#support">Support</a></div>\n'
    "<div><strong>Disclaimer:</strong> Not affiliated with Valve or the Decky Loader project. Plugin information comes from public GitHub "
    "repositories, and every plugin belongs to its own authors; DeckyHub doesn't review, own or endorse them. Plugins are installed at your own "
    "risk, so look at a plugin's repository before you install it.</div>\n"
    "</div></footer>"
)


FOOTER_UK = (
    '<footer><div class="wrap">\n'
    f'<div>DeckyHub має відкритий код за ліцензією GPL-3.0-or-later · <a href="{REPO}">Код</a> · <a href="{SITE}releases.html">Нотатки до релізів</a> · '
    f'<a href="{SITE}press">Преса</a> · <a href="{REPO}/issues">Повідомити про проблему</a> · <a href="{REPO}/releases.atom">Стрічка релізів</a> · <a href="{SITE}uk/about.html#support">Підтримка</a></div>\n'
    "<div><strong>Відмова від відповідальності:</strong> Не пов'язаний із Valve чи проєктом Decky Loader. Інформація про плагіни надходить із публічних "
    "репозиторіїв GitHub, а кожен плагін належить його авторам; DeckyHub не перевіряє, не володіє й не схвалює їх. Плагіни встановлюються на ваш "
    "власний ризик, тож перегляньте репозиторій плагіна перед встановленням.</div>\n"
    "</div></footer>"
)


# The rules the hand-written pages share; each page's own style follows and may override them.
BASE_STYLE = """\
:root{color-scheme:dark;--bg:#10151f;--panel:#182131;--line:#2e405a;--text:#eef4ff;--muted:#b6c3d4;--dim:#8a9bb2;--accent:#1d75cc;--accent2:#4b9cf0;--warn:#e8b54a}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;font-family:system-ui,sans-serif;background:var(--bg);color:var(--text);line-height:1.6}
a{color:var(--accent2)}
.wrap{max-width:860px;margin:auto;padding:0 20px}
header{padding:56px 0 24px}
h1{font-size:clamp(2rem,5vw,2.8rem);line-height:1.15;margin:0 0 10px;letter-spacing:-.02em}
.sub{color:var(--muted);margin:0}
code{background:#0f1724;border:1px solid var(--line);border-radius:4px;padding:1px 5px;font-size:.88em;overflow-wrap:anywhere}
footer{padding:36px 0;border-top:1px solid var(--line);color:var(--dim);font-size:.88rem;margin-top:36px}"""


def nav(current: str | None = None, lang: str = "en", switch: tuple[str, str, str] | None = None) -> str:
    """switch: (label, address, hreflang) of the same page in the other language, last in the menu."""
    uk = lang == "uk"
    links = "".join(
        f'<a href="{address}"' + (' aria-current="page"' if key == current else "") + f">{label}</a>"
        for key, label, address in (LINKS_UK if uk else LINKS)
    ) + (f'<a href="{switch[1]}" hreflang="{switch[2]}" lang="{switch[2]}">{switch[0]}</a>' if switch else "")
    return (
        f'<nav class="site-nav" aria-label="{"Головна навігація" if uk else "Main navigation"}"><div class="site-nav-inner"><a class="site-brand" href="{SITE + "uk/" if uk else SITE}">DeckyHub</a>'
        f'<div class="site-links">{links}</div></div></nav>'
    )


def apply(page: str, lang: str = "en", switch: tuple[str, str, str] | None = None) -> str:
    """The page with its shell placeholders filled in (in Ukrainian for lang="uk")."""
    page = re.sub(r"<!-- site-nav(?::\s*([\w-]+))? -->", lambda match: nav(match.group(1), lang, switch), page)
    page = page.replace("/* site-base-style */", BASE_STYLE)
    return page.replace("<!-- site-footer -->", FOOTER_UK if lang == "uk" else FOOTER).replace(
        "/* site-nav-style */", NAV_STYLE + chr(10) + MOTION_STYLE + chr(10) + DECK_STYLE
    )
