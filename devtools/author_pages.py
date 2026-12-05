"""Author pages, plugins/author/<owner>.html: every registry plugin of one GitHub account, each with its repository
link and the same audit facts its own page shows. Facts only: the plugins are listed A to Z, never ranked or scored."""

from html import escape

from catalog_pages import category_url
from page_shell import SITE, PageSpec, json_ld, page
from page_text import author_url, compact, fit, nice_date, owner_of
from plugin_badges import NOT_REVIEWED, safety_chips
from plugin_data import store_activity, total_downloads, valid_count
from plugin_detail import audit_facts


def by_author(apps: list[dict]) -> dict[str, list[dict]]:
    """{page address: that account's plugins, A to Z}. GitHub names are case-insensitive, so one account is one page."""
    groups: dict[str, list[dict]] = {}
    for app in apps:
        groups.setdefault(author_url(owner_of(app)), []).append(app)
    return {url: sorted(group, key=lambda app: app["name"].casefold()) for url, group in groups.items()}


def plugin_section(app: dict, data: dict) -> str:
    key = app["repo"].casefold()
    stats, scans = data["stats"].get(key) or {}, data["scans"].get(key) or {}
    releases = (data.get("releases") or {}).get(key)
    badges, stats, scans, _, _ = audit_facts(
        app, stats, scans, data["warnings"], data["reports"], data.get("vt"), releases
    )
    repo = app["repo"]
    facts = [
        f'<li><strong><a href="{category_url(app["category"])}">{escape(app["category"])}</a></strong>Category</li>',
        f'<li class="wide"><strong><a href="https://github.com/{escape(repo)}">{escape(repo)}</a></strong>Repository</li>',
    ]
    if (total := total_downloads(stats)) is not None:
        facts.append(
            f"<li><strong>{compact(total)}</strong>Approximate activity (repeat downloads included; not unique installs)</li>"
        )
    if stats.get("stars") is not None:
        facts.append(f"<li><strong>{compact(stats['stars'])}</strong>GitHub stars</li>")
    if stats.get("updated"):
        facts.append(f"<li><strong>{nice_date(stats['updated'])}</strong>Latest release</li>")
    elif not valid_count(stats.get("downloads")) and store_activity(stats) is None:
        facts.append("<li><strong>Not known</strong>No release or download data for it in the registry yet</li>")
    explained = (
        "<ul class='badges'>" + "".join(badges) + "</ul>"
        if badges
        else "<p>No labels: it doesn't run as root, and no audit warnings or virus scan findings are known for it.</p>"
    )
    title = app.get("title") or app["name"]
    return f"""<section>
<h2 id="{escape(app["id"])}"><a href="/plugins/{escape(app["id"])}.html">{escape(title)}</a></h2>
<p>{escape(app.get("description") or "Its author hasn't said what it does.")}</p>
{safety_chips(badges)}
<ul class="facts">{"".join(facts)}</ul>
<details class="more"><summary>What these labels mean</summary>{explained}</details>
</section>"""


def author_page(shell: dict[str, str], url: str, apps: list[dict], data: dict) -> str:
    owner = owner_of(apps[0])
    count = f"{len(apps)} {'plugin' if len(apps) == 1 else 'plugins'}"
    body = f"""<p class="crumbs"><a href="/">DeckyHub</a> › <a href="/plugins/">Plugins</a> › {escape(owner)}</p>
<h1>Decky plugins by {escape(owner)}</h1>
<p class="lead">{count} in DeckyHub's registry from the GitHub account <a href="https://github.com/{escape(owner)}">{escape(owner)}</a>, listed A to Z. Each shows what DeckyHub's checks found and what they could not find, so you can decide.</p>
<p class="note">{NOT_REVIEWED} The registry has no author field: this page groups plugins by the owner of their GitHub repository, which isn't proof that one person or team wrote them.</p>
{"".join(plugin_section(app, data) for app in apps)}"""
    title = fit(f"Decky plugins by {owner} | DeckyHub", 60)
    names = ", ".join(app["name"] for app in apps[:3])
    summary = fit(f"{count} for Decky Loader by {owner} on GitHub, including {names}, with their security facts.", 160)
    path = url.lstrip("/")
    trail = json_ld(
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "DeckyHub", "item": SITE},
                {"@type": "ListItem", "position": 2, "name": "Plugins", "item": f"{SITE}plugins/"},
                {"@type": "ListItem", "position": 3, "name": owner},
            ],
        }
    )
    about = json_ld(
        {
            "@type": "CollectionPage",
            "name": f"Decky plugins by {owner}",
            "url": SITE + path,
            "about": {"name": owner, "url": f"https://github.com/{owner}"},
        }
    )
    return page(shell, PageSpec(title, summary, path, body, [trail, about]))


def write_author_pages(out, shell: dict[str, str], apps: list[dict], data: dict) -> list[tuple[str, str]]:
    """Writes plugins/author/<owner>.html for every owner; returns (url, lastmod) for the sitemap."""
    (out / "plugins" / "author").mkdir(parents=True, exist_ok=True)
    urls = []
    for url, group in by_author(apps).items():
        (out / url.lstrip("/")).write_text(author_page(shell, url, group, data), encoding="utf-8")
        newest = max(
            ((data["stats"].get(app["repo"].casefold()) or {}).get("updated") or "" for app in group), default=""
        )
        urls.append((SITE + url.lstrip("/"), newest[:10]))
    return urls
