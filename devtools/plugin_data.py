"""What the pages are built from: the registry's published data, its download counts, and the paired-devices info file."""

import json
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scan_format import external_results, scan_kind

REGISTRY_RAW = "https://raw.githubusercontent.com/mazillka/deckyhub-registry/"


STATS_URL = REGISTRY_RAW + "release-index/stats.json"


RELEASES_URL = REGISTRY_RAW + "release-index/releases.json"


SCANS_URL = REGISTRY_RAW + "virus-scans/plugins.json"


METADEFENDER_URL = REGISTRY_RAW + "metadefender-reports/reports.json"


VIRUSTOTAL_URL = REGISTRY_RAW + "virustotal-reports/reports.json"


WARNINGS_URL = REGISTRY_RAW + "refs/heads/main/registry/warnings.json"


VIDEOS_URL = REGISTRY_RAW + "refs/heads/main/registry/videos.json"


def warning_texts(table: dict) -> dict[str, tuple[str, str]]:
    """{id: (label, hint)} of a warnings.json table, leaving out an entry that lacks either."""
    return {
        code: (item["label"], item["hint"])
        for code, item in table.items()
        if isinstance(item, dict) and all(isinstance(item.get(key), str) and item[key] for key in ("label", "hint"))
    }


# What the audit's warnings are called and mean, from the registry's warnings.json. This copy stands in when the
# build can't read the registry's: without a label, a plugin page would leave the warning out.
WARNINGS = warning_texts(json.loads(Path(__file__).with_name("warnings.json").read_text(encoding="utf-8"))["warnings"])


def fetch(url: str) -> str | None:
    try:
        with urllib.request.urlopen(
            urllib.request.Request(url, headers={"User-Agent": "deckyhub-site"}), timeout=60
        ) as response:
            return response.read().decode("utf-8")
    except Exception as error:  # noqa: BLE001 - the pages go out without that data
        print(f"warning: {url}: {error}", file=sys.stderr)
        return None


def fetch_json(url: str, key: str) -> dict:
    text = fetch(url)
    try:
        return (json.loads(text).get(key) or {}) if text else {}
    except (ValueError, AttributeError):
        return {}


def required_json(url: str, key: str) -> dict:
    """fetch_json() for data the pages can't do without: built without it, a plugin would look as if it had no audit
    warnings, didn't run as root or had no VirusTotal report yet. The build stops instead, and the site published last
    stays up."""
    data = fetch_json(url, key)
    if not data:
        raise SystemExit(f"error: no {key} from {url}: the site isn't built without it")
    return data


MAX_SAFE_COUNT = 2**53 - 1


def valid_count(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= MAX_SAFE_COUNT


def store_only(app: dict) -> bool:
    """Nothing is offered from GitHub: the registry's `store` without `githubUpdates`."""
    return app.get("store") is True and app.get("githubUpdates") is not True


# What stats.json says about a GitHub release: nothing a store-only plugin's pages may show.
GITHUB_ONLY_STATS = (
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


def shown_stats(app: dict, stats: dict) -> dict:
    """The stats a page may show. A plugin only in the Decky store has no release worth judging in its repository (what
    is left there is an old build): its warnings and root flag would describe something nobody installs."""
    return {key: value for key, value in stats.items() if key not in GITHUB_ONLY_STATS} if store_only(app) else stats


def store_activity(stats: dict) -> int | None:
    """New counters require both valid lists; fall back to the legacy store download count."""
    store = stats.get("store") or {}
    activity = store.get("activity") or {}
    downloads, updates = activity.get("downloads"), activity.get("updates")
    if valid_count(downloads) and valid_count(updates) and valid_count(downloads + updates):
        return downloads + updates
    legacy = store.get("downloads")
    return legacy if valid_count(legacy) else None


def total_downloads(stats: dict) -> int | None:
    """Approximate GitHub + store downloads/updates; repeat activity is not a unique-install count."""
    github = stats.get("downloads")
    github = github if valid_count(github) else None
    store = store_activity(stats)
    if github is None and store is None:
        return None
    total = (github or 0) + (store or 0)
    return total if valid_count(total) else None


def load_data() -> dict:
    """What the pages are built from: stats, scans, MetaDefender reports and the audit warnings' labels."""
    return {
        "stats": required_json(STATS_URL, "plugins"),
        "scans": required_json(SCANS_URL, "plugins"),
        "reports": required_json(METADEFENDER_URL, "reports"),
        "vt": required_json(VIRUSTOTAL_URL, "reports"),
        "releases": required_json(RELEASES_URL, "releases"),
        "videos": {repo.casefold(): items for repo, items in fetch_json(VIDEOS_URL, "videos").items()},
        "warnings": {**WARNINGS, **warning_texts(fetch_json(WARNINGS_URL, "warnings"))},
    }


def new_project(stats: dict, now: datetime | None = None) -> bool:
    """The New project badge, as the app decides it: a GitHub repository under 30 days old. No readable date isn't new."""
    try:
        created = datetime.fromisoformat(str(stats.get("created")).replace("Z", "+00:00"))
        return (now or datetime.now(timezone.utc)) - created < timedelta(days=30)
    except (ValueError, TypeError):
        return False


# What the Self-updater badge says, in the app's words (src/findings.ts and en.ts there).
SELF_UPDATE_HINTS = {
    "own": "A check found signs in the source code that the plugin can download and replace its own code without Decky Loader's installer. This doesn't prove how it behaves, and the check can miss such code. Scans and warnings cover only the release they looked at.",
    "own-root": "A check found signs in the source code that the plugin can download and replace its own code without Decky Loader's installer, and it asks to run as root: code it downloads that way could do anything on your device. This doesn't prove how it behaves, and the check can miss such code.",
    "decky": "A check found signs in the source code that the plugin can hand a new release of itself to Decky Loader's installer. This doesn't prove how it behaves, and the check can miss such code. Scans and warnings cover only the release they looked at.",
}


def self_update_hint(stats: dict) -> str | None:
    """The sentence for how a plugin updates itself, or None: no updater found, or a method not known here."""
    method = stats.get("selfUpdate")
    if method == "own" and stats.get("root"):
        method = "own-root"
    return SELF_UPDATE_HINTS.get(method)


# Why a plugin is marked Deprecated, in the app's words (src/findings.ts and en.ts there).
DEPRECATED_HINTS = {
    "archived": "The repository is archived on GitHub, so it takes no changes.",
    "author": "Its author says it is deprecated or no longer maintained.",
    "registry": "DeckyHub's registry maintainers marked it as deprecated. That isn't a statement by its author.",
}


def deprecated_hint(stats: dict) -> str | None:
    """The sentence for why a plugin is deprecated, or None: not marked, or a reason not known here."""
    return DEPRECATED_HINTS.get(stats.get("deprecated"))


def plugin_info(apps: list[dict], data: dict) -> dict:
    """What the Paired devices page shows for each installed plugin it can match to the registry: one compact record
    per repository (lowercase owner/name) with its numbers, badges and virus scan, plus the audit warnings' labels."""
    stats, scans, reports, vt = data["stats"], data["scans"], data["reports"], data.get("vt")
    plugins = {}
    for app in apps:
        key = app["repo"].casefold()
        stat, scan = shown_stats(app, stats.get(key) or {}), {} if store_only(app) else scans.get(key) or {}
        record: dict = {"id": app["id"], "name": app["name"]}
        for field in ("downloads", "stars", "updated", "root", "fork"):
            if stat.get(field) not in (None, False, ""):
                record[field] = stat[field]
        store = stat.get("store") or {}
        if valid_count(store.get("downloads")):
            record["storeDownloads"] = store["downloads"]
        activity = store.get("activity") or {}
        if valid_count(activity.get("downloads")) and valid_count(activity.get("updates")):
            record["storeActivity"] = {"downloads": activity["downloads"], "updates": activity["updates"]}
        if stat.get("ai"):
            record["ai"] = True
        if self_update_hint(stat):
            record["selfUpdate"] = self_update_hint(stat)
        if deprecated_hint(stat):
            replacement = f" Named replacement: {stat['replacedBy']}." if stat.get("replacedBy") else ""
            record["deprecated"] = deprecated_hint(stat) + replacement
        if new_project(stat):
            record["newProject"] = True
        if stat.get("rust"):
            record["rust"] = True
        if funding := [link for link in stat.get("funding") or [] if str(link.get("url", "")).startswith("https://")]:
            record["funding"] = funding
        for field in ("warnings", "prereleaseWarnings"):
            if stat.get(field):
                record[field] = list(stat[field])
        stable = next(
            (item for item in (data.get("releases") or {}).get(key) or [] if not item.get("prerelease")), None
        )
        if stable and stable.get("tag_name"):
            record["latest"] = stable["tag_name"]
        for channel_name in ("stable", "prerelease"):
            channel = scan.get(channel_name)
            if channel and channel.get("clamav"):
                found = {
                    "tag": channel.get("tag", ""),
                    "kind": scan_kind(channel, reports, vt),
                    "prerelease": channel_name == "prerelease",
                }
                for name, item in (("clamav", channel.get("clamav")), ("yara", channel.get("yara"))):
                    if item:
                        found[name] = item.get("result")
                for name, flagged, total in external_results(channel, reports, vt):
                    found["virusTotal" if name == "VirusTotal" else "metaDefender"] = [flagged, total]
                record["scan"] = found
                break
        plugins[key] = record
    return {"warnings": {code: list(pair) for code, pair in data["warnings"].items()}, "plugins": plugins}
