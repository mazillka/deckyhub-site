"""A plugin's own page, plugins/<id>.html: its facts, badges, install steps, release notes and scans."""

import re
from html import escape
from urllib.parse import quote

from catalog_pages import category_url
from issues_page import prerelease_only
from page_shell import SITE, PageSpec, json_ld, page
from page_text import author_url, compact, fit, nice_date, owner_of, plain_notes
from plugin_badges import NOT_REVIEWED, badges_of, safety_chips
from plugin_data import store_activity, store_only, total_downloads, valid_count
from remote_panel import remote_install_picker
from scan_format import code_facts, security_scans


def whats_new(releases: list | None, repo_url: str) -> str:
    """The newest stable release's notes (the newest pre-release's when there is no stable one), as a page section.
    A release without notes says so: an older release's notes would read as the newest one's."""
    release = next((item for item in releases or [] if not item.get("prerelease")), releases[0] if releases else None)
    if not release or not release.get("tag_name"):
        return ""
    url = release.get("html_url") or ""
    if not url.startswith(repo_url + "/"):
        url = f"{repo_url}/releases"
    when = nice_date(release.get("published_at"))
    label = f"{release['tag_name']} (pre-release)" if release.get("prerelease") else release["tag_name"]
    heading = f'<h2 id="whats-new">What&#8217;s new in {escape(label)}</h2>'
    notes = plain_notes(release.get("body"))
    if not notes:
        return (
            f"{heading}<p>This release{' of ' + when if when else ''} has no written notes. "
            f'<a href="{escape(url)}">See it on GitHub</a>.</p>'
        )
    return (
        f"{heading}<p>{escape(notes)}</p>"
        f'<p class="note">From the plugin author&#8217;s release notes{" of " + when if when else ""}. '
        f'<a href="{escape(url)}">Read them in full on GitHub</a>.</p>'
    )


STORE_ONLY_NOTE = '<p class="note">Its author distributes it through the <a href="https://plugins.deckbrew.xyz/plugins">Decky store</a>. DeckyHub lists it but offers no GitHub download: install it from the store inside Decky.</p>'

STORE_DEFAULT_NOTE = '<p class="note">The <a href="https://plugins.deckbrew.xyz/plugins">Decky store</a> lists this plugin, so DeckyHub updates it from there by default and installs nothing for it unless you choose GitHub for an installed copy. What this page says about releases and checks is about GitHub, not the store version.</p>'


def store_note(app: dict) -> str:
    if store_only(app):
        return STORE_ONLY_NOTE
    return STORE_DEFAULT_NOTE if app.get("store") is True else ""


def install_steps(app: dict, name: str) -> str:
    """The "How to install" steps: through DeckyHub, or for a plugin only in the Decky store, through Decky's own store."""
    if store_only(app):
        steps = [
            "Open Decky Loader's Quick Access menu (the plug icon) in Gaming Mode and choose <strong>Store</strong>.",
            f"Search for <strong>{escape(name)}</strong>.",
            "Press <strong>Install</strong>. Decky Loader downloads it from its "
            '<a href="https://plugins.deckbrew.xyz/plugins">store</a>, so the install counts for its author there.',
        ]
    else:
        steps = [
            'Get <a href="/#install">DeckyHub</a> on your Steam Deck if you do not have it yet.',
            f"In Gaming Mode open DeckyHub's <strong>Discover</strong> tab and search for <strong>{escape(name)}</strong>.",
            "Press <strong>Install</strong>. DeckyHub hands the release to "
            '<a href="https://decky.xyz/">Decky Loader</a>'
            "'s own installer and checks its SHA-256 whenever GitHub publishes one.",
        ]
    return "\n".join(f"<li><span>{step}</span></li>" for step in steps)


SHOT_VIEWER = """(function(){var d=document.getElementById("shot-view"),l=[].slice.call(document.querySelectorAll(".shots a")),i=0;if(!d||!d.showModal)return;
function show(n){i=(n+l.length)%l.length;d.querySelector("img").src=l[i].href}
l.forEach(function(a,n){a.addEventListener("click",function(e){e.preventDefault();show(n);d.showModal()})});
d.querySelector(".prev").onclick=function(){show(i-1)};d.querySelector(".next").onclick=function(){show(i+1)};d.querySelector(".close").onclick=function(){d.close()};
d.addEventListener("click",function(e){if(e.target===d)d.close()});
d.addEventListener("keydown",function(e){if(e.key==="ArrowLeft")show(i-1);else if(e.key==="ArrowRight")show(i+1)})})();"""


def screenshots(stats: dict) -> str:
    """Up to four pictures from the plugin's README (the registry's stats.json), said to be its author's own."""
    urls = [url for url in stats.get("screenshots") or [] if isinstance(url, str) and url.startswith("https://")][:4]
    if not urls:
        return ""
    # A placeholder size (the audit wants one so the page does not jump); CSS height:auto keeps each picture's own ratio.
    pictures = "".join(
        f'<a href="{escape(url)}" rel="noopener"><img src="{escape(url)}" alt="" width="1280" height="800" loading="lazy" referrerpolicy="no-referrer"></a>'
        for url in urls
    )
    # Without JavaScript each picture is still a link to the full image; the script opens it in a dialog instead.
    viewer = (
        '<dialog id="shot-view" class="shot-view" aria-label="Screenshot viewer"><img alt="" width="1280" height="800">'
        '<button type="button" class="prev" aria-label="Previous picture">‹</button>'
        '<button type="button" class="next" aria-label="Next picture">›</button>'
        '<button type="button" class="close" aria-label="Close">×</button></dialog>\n'
        f"<script>{SHOT_VIEWER}</script>\n"
    )
    return f'<div class="shots">{pictures}</div>\n<p class="note">Pictures from its README, as its author posted them.</p>\n{viewer}'


def videos_section(videos: list | None) -> str:
    """Videos about the plugin from the registry's videos.json: YouTube links only, at most five, all text escaped."""
    items = [
        item
        for item in (videos or [])[:5]
        if isinstance(item, dict)
        and all(isinstance(item.get(key), str) and item[key] for key in ("title", "channel", "url"))
        and re.match(r"https://(www\.)?(youtube\.com|youtu\.be)/", item["url"])
    ]
    if not items:
        return ""
    links = "".join(
        f'<li><a href="{escape(item["url"])}" rel="noopener">{escape(item["title"])}</a> <span style="color:var(--dim)">· {escape(item["channel"])}</span></li>'
        for item in items
    )
    return (
        f'<h2 id="videos">Videos about it</h2>\n<ul>{links}</ul>\n'
        '<p class="note">Added by pull request to the DeckyHub registry. A video is listed because it is about this plugin; '
        "DeckyHub doesn't review or vouch for what is said in it.</p>\n"
    )


def audit_facts(
    app: dict,
    stats: dict,
    scans: dict,
    warnings: dict,
    reports: dict | None,
    vt_reports: dict | None,
    releases: list | None,
) -> tuple[list[str], dict, dict, dict | None, dict | None]:
    """What the page's labels say about a plugin: (badge list items, stats, scans, reports, vt_reports), the last four
    with what a Decky store-only plugin must not show taken out. Shared by the plugin page and the author page."""
    description = app.get("description") or ""
    # A plugin only in the Decky store has no release worth judging in its repository (what is left there is an old
    # build): its scans, audit warnings and root flag would describe something nobody installs, so none are shown.
    if store_only(app):
        scans, reports, vt_reports = {}, {}, {}
        stats = {
            key: value
            for key, value in stats.items()
            if key
            not in (
                "root",
                "fork",
                "warnings",
                "prereleaseWarnings",
                "ai",
                "rust",
                "created",
                "selfUpdate",
                "selfUpdateSigns",
            )
        }
    badges = badges_of(stats, scans, warnings, reports, vt_reports)
    if not store_only(app) and prerelease_only(releases or []):
        badges.insert(
            0,
            '<li><span class="badge warn">Pre-release only</span> It has no stable release, so DeckyHub offers its pre-releases, which may be unfinished or buggy.</li>',
        )
    # A plugin with no scan record must not read as all clear: say that nothing is known.
    if not store_only(app) and not (scans.get("stable") or scans.get("prerelease")):
        badges.insert(
            0,
            '<li><span class="badge warn">Not scanned yet</span> DeckyHub has no virus scan result for the releases of this plugin, so these labels can&#8217;t tell you anything about them, either way.</li>',
        )
    # A pre-release scanned beside the stable one: say what a pre-release is.
    if not store_only(app) and scans.get("prerelease") and not prerelease_only(releases or []):
        badges.append(
            '<li><span class="badge warn">Pre-release</span> A pre-release of this plugin is scanned too. It may be unfinished or buggy, and DeckyHub installs it only if you choose its Pre-release channel.</li>'
        )
    if not description.strip():
        badges.insert(
            0,
            '<li><span class="badge warn">No description</span> Its author hasn\'t said what it does. Check its repository before installing.</li>',
        )
    return badges, stats, scans, reports, vt_reports


def author_badge(app: dict) -> str:
    """The README badge an author can copy. It only says the plugin is listed, not that it was checked."""
    image = "https://img.shields.io/badge/Listed_on-DeckyHub-1d75cc"
    markdown = f"[![Listed on DeckyHub]({image})]({SITE}plugins/{app['id']}.html)"
    return f"""<details class="more"><summary>For the author: README badge</summary>
<p>Add this to your plugin's README to link to this page:</p>
<p><img src="{image}" alt="Listed on DeckyHub" width="126" height="20" loading="lazy"></p>
<pre style="white-space:pre-wrap;overflow-wrap:anywhere;user-select:all"><code>{escape(markdown)}</code></pre>
</details>"""


def plugin_page(
    shell: dict[str, str],
    app: dict,
    stats: dict,
    scans: dict,
    warnings: dict,
    others: list[dict],
    reports: dict | None = None,
    vt_reports: dict | None = None,
    *,
    releases: list | None = None,
    videos: list | None = None,
    same_author: list[dict] | None = None,
    shares_name: bool = False,
) -> str:
    name, repo, category, description = app["name"], app["repo"], app["category"], app.get("description") or ""
    repo_url = f"https://github.com/{repo}"
    owner = owner_of(app)
    # Two plugins can share a name (a fork and the original): the owner tells their pages apart.
    shown = f"{name} by {owner}" if shares_name else name
    facts = [
        f"<li><strong>{escape(category)}</strong>Category</li>",
        f'<li><strong><a href="https://github.com/{escape(owner)}">{escape(owner)}</a></strong>Author · <a href="{author_url(owner)}">All its plugins in DeckyHub</a></li>',
    ]
    for link in stats.get("funding") or []:
        label = escape(str(link.get("platform", "")).replace("_", " ").title())
        facts.append(
            f'<li><strong><a href="{escape(link["url"])}" rel="noopener">Support on {label}</a></strong>Funding</li>'
        )
    total = total_downloads(stats)
    store_count = store_activity(stats)
    github_count = stats.get("downloads")
    github_count = github_count if valid_count(github_count) else None
    combined = bool(github_count and store_count)
    caveat = "" if combined else " (repeat downloads included; not unique installs)"
    if total is not None and combined:
        facts.append(
            f"<li><strong>{compact(total)}</strong>Approximate activity (repeat downloads included; not unique installs)</li>"
        )
    if github_count is not None:
        facts.append(
            f"<li><strong>{compact(github_count)}</strong>GitHub downloads{caveat if github_count else ''}</li>"
        )
    if valid_count(stats.get("downloadsWeek")):
        facts.append(
            f"<li><strong>{compact(stats['downloadsWeek'])}</strong>GitHub downloads in the last 7 days (repeat downloads included)</li>"
        )
    if store_count is not None:
        activity = (stats.get("store") or {}).get("activity")
        label = "Decky store downloads + updates" if activity else "Decky store downloads"
        facts.append(
            f'<li><strong>{compact(store_count)}</strong><a href="https://plugins.deckbrew.xyz/plugins">{label}</a> (matched by name){caveat if store_count else ""}</li>'
        )
    if stats.get("stars") is not None:
        facts.append(f"<li><strong>{compact(stats['stars'])}</strong>GitHub stars</li>")
    if stats.get("updated"):
        facts.append(f"<li><strong>{nice_date(stats['updated'])}</strong>Latest release</li>")
    stable = next((item for item in releases or [] if not item.get("prerelease")), None)
    if stable and stable.get("tag_name") and not store_only(app):
        facts.append(f"<li><strong>{escape(stable['tag_name'])}</strong>Latest stable version</li>")
    badges, stats, scans, reports, vt_reports = audit_facts(app, stats, scans, warnings, reports, vt_reports, releases)
    at = next((index for index, other in enumerate(others) if other["id"] == app["id"]), -1)
    related = [other for other in others[at + 1 :] + others[: max(at, 0)] if other["id"] != app["id"]][:6]
    mine = [other for other in same_author or [] if other["id"] != app["id"]][:8]
    crumbs = (
        f'<p class="crumbs"><a href="/">DeckyHub</a> › <a href="/plugins/">Plugins</a> › '
        f'<a href="{category_url(category)}">{escape(category)}</a> › {escape(name)}</p>'
    )
    only_store = store_only(app)
    scan_details = (
        '<details class="more"><summary>Security</summary>'
        "<p>DeckyHub has no GitHub release of this plugin to scan, so it shows no scan results here. "
        'It is distributed through the <a href="https://plugins.deckbrew.xyz/plugins">Decky store</a>, whose team reviews what it lists. '
        f"Check its repository before installing: DeckyHub doesn't make, review or vouch for {escape(name)}.</p></details>"
        if only_store
        else f"""<details class="more"><summary>Security scan details</summary>
<p>Every ZIP DeckyHub offers is scanned with ClamAV and with YARA rules (YARA Forge's core set), and the same scans are shown in the app. The registry also sends each ZIP to VirusTotal and MetaDefender, uploading it if they haven't seen it yet, and their results are matched by the file's SHA-256.</p>
{security_scans(scans, reports or {}, vt_reports)}
{code_facts(scans)}
<p class="note">DeckyHub doesn't make, review or vouch for {escape(name)}; it installs at your own risk. The scans only catch known malware, and malware can be built to get past them, so a clean scan isn't proof of safety. Only the <a href="https://plugins.deckbrew.xyz/">Decky plugin store</a> reviews plugins by hand. Check its repository before installing.</p>
</details>"""
    )
    body = f"""{crumbs}
<h1>{escape(shown)}</h1>
<p class="lead">{escape(description)}</p>
{screenshots(stats)}{store_note(app)}<p class="cta"><a class="btn" href="#how-to-install">{"Install from the Decky store" if store_only(app) else "Install with DeckyHub"}</a><a class="btn ghost" href="{escape(repo_url)}">Source on GitHub</a>{"" if store_only(app) else '<button type="button" class="btn ghost" id="remote-open" aria-haspopup="dialog">Send to device (experimental)</button>'}</p>
<h2 id="safety">Safety at a glance</h2>
{safety_chips(badges)}
<p class="note">{NOT_REVIEWED}</p>
<details class="more"><summary>What these labels mean</summary>
{"<ul class='badges'>" + "".join(badges) + "</ul>" if badges else "<p>No labels: it doesn't run as root, and no audit warnings or virus scan findings are known for it.</p>"}
<p class="note">Browsing this plugin on GitHub? The free <a href="https://github.com/mazillka/deckyhub-ext">Deckyhub browser extension</a> shows these labels and scans there.</p>
</details>
<ul class="facts">{"".join(facts)}<li class="wide"><strong><a href="{escape(repo_url)}">{escape(repo)}</a></strong>Repository</li></ul>
{videos_section(videos)}<p class="note"><a href="https://www.youtube.com/results?search_query={quote(name + " Decky", safe="")}">Search YouTube</a> for videos about it (what the search finds isn't checked).</p>
{"" if store_only(app) else whats_new(releases, repo_url)}
<h2 id="how-to-install">How to install</h2>
<ol class="steps">
{install_steps(app, name)}
</ol>
<p class="note">Check that the owner and repository, <strong>{escape(repo)}</strong>, are the ones you expect: a plugin's name alone may not identify the right project. {"You can also download" if store_only(app) else "Prefer your phone or computer? Use <em>Send to device</em> above, or download"} the ZIP from its <a href="{escape(repo_url)}/releases">releases</a> and install it from Decky's developer settings.</p>
{"" if store_only(app) else remote_install_picker(app["id"], badges)}
{scan_details}
{author_badge(app)}
{f'<h2>More from {escape(owner)}</h2><ul class="list">' + "".join(f'<li><a href="/plugins/{escape(other["id"])}.html">{escape(other["name"])}<small>{escape(other.get("description") or "")}</small></a></li>' for other in mine) + "</ul>" if mine else ""}
{f'<h2>More {escape(category)} plugins</h2><ul class="list">' + "".join(f'<li><a href="/plugins/{escape(other["id"])}.html">{escape(other["name"])}<small>{escape(other.get("description") or "")}</small></a></li>' for other in related) + f'</ul><p><a href="{category_url(category)}">See all {len(others)} {escape(category)} plugins</a></p>' if related else ""}"""
    data = {
        "@type": "SoftwareApplication",
        "name": name,
        "description": description,
        "url": f"{SITE}plugins/{app['id']}.html",
        "applicationCategory": "UtilitiesApplication",
        "applicationSubCategory": f"Decky Loader plugin: {category}",
        "operatingSystem": "SteamOS",
        "sameAs": [repo_url],
        "isAccessibleForFree": True,
        # No @type: a GitHub account may be a person or an organization.
        "author": {"name": owner, "url": f"https://github.com/{owner}"},
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
    }
    if total_downloads(stats) is not None:
        data["interactionStatistic"] = {
            "@type": "InteractionCounter",
            "interactionType": "https://schema.org/DownloadAction",
            "userInteractionCount": total_downloads(stats),
        }
    if stats.get("updated"):
        data["dateModified"] = stats["updated"]
    trail = json_ld(
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "DeckyHub", "item": SITE},
                {"@type": "ListItem", "position": 2, "name": "Plugins", "item": f"{SITE}plugins/"},
                {"@type": "ListItem", "position": 3, "name": category, "item": SITE + category_url(category)[1:]},
                {"@type": "ListItem", "position": 4, "name": name},
            ],
        }
    )
    # Search results show about 60 characters of a title and 155 of a description.
    title = f"{shown}: Decky Loader plugin | DeckyHub"
    if len(title) > 60:
        title = f"{fit(shown, 40)} | DeckyHub"
    tail = (
        " A Decky Loader plugin; install it from the Decky store."
        if only_store
        else " A Decky Loader plugin; install it from Gaming Mode with DeckyHub."
    )
    cut = fit(description.rstrip("."), 155 - len(tail))
    summary = (
        cut + ("" if cut.endswith("…") else ".") + tail
        if description
        else f"{name}, a {category} Decky Loader plugin."
        + (
            " Install it from the Decky store."
            if only_store
            else " Install and update it from Gaming Mode with DeckyHub."
        )
    )
    summary = fit(summary, 160)
    return page(shell, PageSpec(title, summary, f"plugins/{app['id']}.html", body, [trail, json_ld(data)]))
