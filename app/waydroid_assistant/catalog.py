"""Catalogue MicroG RE et ReVanced (dépôts GitHub), sans dépendance GTK.

- MicroG RE : https://github.com/MorpheApp/MicroG-RE
- ReVanced / ReVanced Extended (non-root) :
  https://github.com/FiorenMas/Revanced-And-Revanced-Extended-Non-Root

Seules les variantes compatibles Waydroid (universelles, x86_64 et x86) sont
gardées pour le catalogue ReVanced : Waydroid tourne sur un PC x86_64.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any

from . import net, paths
from .i18n import T

MICROG_REPO = "MorpheApp/MicroG-RE"
REVANCED_REPO = "FiorenMas/Revanced-And-Revanced-Extended-Non-Root"
MICROG_LATEST_API = f"https://api.github.com/repos/{MICROG_REPO}/releases/latest"
MICROG_PAGE = f"https://github.com/{MICROG_REPO}"
REVANCED_ALL_API = f"https://api.github.com/repos/{REVANCED_REPO}/releases/tags/all"
REVANCED_PAGE = f"https://github.com/{REVANCED_REPO}"
CACHE_TTL = 30 * 60  # secondes

# Nom lisible des applications ReVanced.
APP_NAMES: dict[str, str] = {
    "youtube": "YouTube",
    "youtube-music": "YouTube Music",
    "youtube-lite": "YouTube Lite",
    "gg-photos": "Google Photos",
    "reddit": "Reddit",
    "tiktok": "TikTok",
    "twitch": "Twitch",
    "instagram": "Instagram",
    "twitter": "X (Twitter)",
    "tumblr": "Tumblr",
    "messenger": "Messenger",
    "soundcloud": "SoundCloud",
    "facebook": "Facebook",
    "threads": "Threads",
    "discord": "Discord",
    "googlenews": "Google News",
    "protonvpn": "Proton VPN",
    "protonmail": "Proton Mail",
    "nova-launcher": "Nova Launcher",
    "fx-file-explorer": "FX File Explorer",
    "solid-explorer": "Solid Explorer",
    "duolingo": "Duolingo",
    "strava": "Strava",
    "adguard": "AdGuard",
    "flightradar24": "Flightradar24",
    "waze": "Waze",
    "lightroom": "Adobe Lightroom",
    "myfitnesspal": "MyFitnessPal",
    "bilibili": "Bilibili",
    "camscanner": "CamScanner",
    "brave": "Brave",
    "ticktick": "TickTick",
    "17track": "17TRACK",
    "psiphon": "Psiphon",
    "windscribe": "Windscribe",
    "amazon": "Amazon",
    "adobe": "Adobe",
    "shazam": "Shazam",
    "whatsapp": "WhatsApp",
    "telegram": "Telegram",
    "pinterest": "Pinterest",
    "pixiv": "Pixiv",
    "photomath": "Photomath",
    "viber": "Viber",
    "aliexpress": "AliExpress",
    "tradingview": "TradingView",
    "tasker": "Tasker",
    "terabox": "TeraBox",
    "zalo": "Zalo",
    "wps": "WPS Office",
    "prime": "Prime Video",
    "chess": "Chess.com",
    "medium": "Medium",
    "gmail": "Gmail",
    "moovit": "Moovit",
    "rar": "RAR",
    "smart": "Smart Recorder",
    "battery": "Battery",
    "network": "Network",
    "showly": "Showly",
    "google": "Google",
    "android": "Android",
    "telegram": "Telegram",
    "truecaller": "Truecaller",
}

# Applications qui demandent MicroG RE pour fonctionner (builds non-root).
MICROG_REQUIRED = {"youtube", "youtube-music", "youtube-lite", "gg-photos"}

# Préfixes d'applications, du plus long au plus court (« youtube-music » avant « youtube »).
_APP_PREFIXES: tuple[str, ...] = tuple(
    sorted({*APP_NAMES, "youtube-music", "youtube-lite", "gg-photos"}, key=len, reverse=True)
)

_ARM_TOKENS = {"arm64-v8a", "armeabi-v7a", "arm64", "armeabi", "arm"}
_ARCH_LABEL = {"universal": "universal", "x86_64": "x86_64", "x86": "x86"}
_KNOWN_PROVIDERS = {"piko", "indrastorms", "rushiranpise", "arandomhooman", "instafel", "scrazzz",
                    "loki", "lavinhoque33", "anddea", "arsclib", "infolib"}


@dataclass
class MicroGVariant:
    name: str
    url: str
    size: int
    kind: str  # universal, universal_noicon, arm64, arm64_noicon, armv7, armv7_noicon
    label_key: str

    @property
    def compatible(self) -> bool:
        """Waydroid x86_64 : la variante universelle est la seule compatible."""
        return self.kind.startswith("universal")


@dataclass
class MicroGRelease:
    version: str
    tag: str
    page_url: str
    variants: list[MicroGVariant] = field(default_factory=list)
    recommended: MicroGVariant | None = None


@dataclass
class Variant:
    app: str
    filename: str
    url: str
    size: int
    arch: str  # universal, x86_64, x86
    channel: str  # stable, beta
    provider: str
    extra: str = ""

    @property
    def arch_label(self) -> str:
        return _ARCH_LABEL.get(self.arch, self.arch)

    @property
    def title(self) -> str:
        label = self.provider
        if self.extra:
            label += f" ({self.extra})"
        return label


@dataclass
class AppEntry:
    slug: str
    name: str
    variants: list[Variant] = field(default_factory=list)

    @property
    def needs_microg(self) -> bool:
        return self.slug in MICROG_REQUIRED


# ------------------------------------------------------------------- cache


def _cache_load() -> dict[str, Any]:
    try:
        data = json.loads(paths.CACHE_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _cache_save(data: dict[str, Any]) -> None:
    try:
        paths.CACHE_HOME.mkdir(parents=True, exist_ok=True)
        paths.CACHE_FILE.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def _cache_get(key: str) -> Any:
    entry = _cache_load().get(key)
    if not isinstance(entry, dict):
        return None
    if time.time() - float(entry.get("ts") or 0) > CACHE_TTL:
        return None
    return entry.get("data")


def _cache_put(key: str, data: Any) -> None:
    cache = _cache_load()
    cache[key] = {"ts": time.time(), "data": data}
    _cache_save(cache)


# ----------------------------------------------------------------- MicroG RE


def classify_microg_asset(name: str) -> str | None:
    lowered = name.lower()
    if not lowered.endswith(".apk"):
        return None
    noicon = "noicon" in lowered
    if "arm64-v8a" in lowered:
        base = "arm64"
    elif "armeabi-v7a" in lowered:
        base = "armv7"
    else:
        base = "universal"
    return f"{base}_noicon" if noicon else base


def parse_microg_release(data: dict[str, Any]) -> MicroGRelease:
    tag = str(data.get("tag_name") or "")
    version = tag.lstrip("vV")
    page = str(data.get("html_url") or MICROG_PAGE)
    variants: list[MicroGVariant] = []
    for asset in data.get("assets") or []:
        if not isinstance(asset, dict):
            continue
        name = str(asset.get("name") or "")
        kind = classify_microg_asset(name)
        if kind is None:
            continue
        variants.append(
            MicroGVariant(
                name=name,
                url=str(asset.get("browser_download_url") or ""),
                size=int(asset.get("size") or 0),
                kind=kind,
                label_key=f"microg.kind.{kind}",
            )
        )
    order = {"universal": 0, "universal_noicon": 1, "arm64": 2, "armv7": 3, "arm64_noicon": 4, "armv7_noicon": 5}
    variants.sort(key=lambda item: (order.get(item.kind, 9), item.name))
    recommended = next((item for item in variants if item.kind == "universal"), None)
    if recommended is None:
        recommended = next((item for item in variants if item.compatible), None)
    if recommended is None and variants:
        recommended = variants[0]
    return MicroGRelease(version=version, tag=tag, page_url=page, variants=variants, recommended=recommended)


def fetch_microg(force: bool = False) -> MicroGRelease:
    if not force:
        cached = _cache_get("microg")
        if isinstance(cached, dict):
            return parse_microg_release(cached)
    data = net.fetch_json(MICROG_LATEST_API)
    if not isinstance(data, dict):
        raise net.NetError(T("net.bad_github"))
    _cache_put("microg", data)
    return parse_microg_release(data)


# ------------------------------------------------------------------- ReVanced


def _detect_arch(tokens: list[str]) -> str | None:
    """Renvoie universal / x86_64 / x86, ou None si l'architecture est ARM (non compatible)."""
    for token in tokens:
        lowered = token.lower()
        if lowered in _ARM_TOKENS:
            return None
        if lowered == "x86_64":
            return "x86_64"
        if lowered == "x86":
            return "x86"
    return "universal"


def parse_revanced_asset(asset: dict[str, Any]) -> Variant | None:
    name = str(asset.get("name") or "")
    if not name.lower().endswith(".apk"):
        return None
    stem = name[:-4]
    lowered = stem.lower()
    slug = ""
    rest = stem
    for prefix in _APP_PREFIXES:
        if lowered == prefix or lowered.startswith(prefix + "-"):
            slug = prefix.lower()
            rest = stem[len(prefix):].lstrip("-")
            break
    if not slug:
        parts = stem.split("-", 1)
        slug = parts[0].lower()
        rest = parts[1] if len(parts) > 1 else ""
    tokens = [token for token in rest.split("-") if token]
    arch = _detect_arch(tokens)
    if arch is None:
        return None
    lowered_tokens = [token.lower() for token in tokens]
    channel = "beta" if "beta" in lowered_tokens else "stable"

    consumed: set[str] = set()
    for token, low in zip(tokens, lowered_tokens):
        if low in _ARM_TOKENS or low in ("x86_64", "x86", "beta", "stable"):
            consumed.add(token)

    provider = ""
    if "morphe" in lowered_tokens:
        provider = "Morphe"
        consumed.add(tokens[lowered_tokens.index("morphe")])
        if "anddea" in lowered_tokens:
            consumed.add(tokens[lowered_tokens.index("anddea")])
    elif "revanced" in lowered_tokens:
        provider = "ReVanced Extended" if "extended" in lowered_tokens else "ReVanced"
        consumed.add(tokens[lowered_tokens.index("revanced")])
        if "extended" in lowered_tokens:
            consumed.add(tokens[lowered_tokens.index("extended")])
    else:
        for token, low in zip(tokens, lowered_tokens):
            if low in _KNOWN_PROVIDERS:
                provider = token.capitalize() if low != "anddea" else "Anddea"
                consumed.add(token)
                break
        if not provider and tokens:
            # Premier jeton restant : nom du fournisseur du build.
            for token in tokens:
                if token not in consumed and not token.isdigit():
                    provider = token.capitalize()
                    consumed.add(token)
                    break

    extra_tokens = [token for token in tokens if token not in consumed]
    extra = " ".join(extra_tokens)
    if not provider:
        provider = "ReVanced" if not extra_tokens else "Build"
    return Variant(
        app=slug,
        filename=name,
        url=str(asset.get("browser_download_url") or ""),
        size=int(asset.get("size") or 0),
        arch=arch,
        channel=channel,
        provider=provider,
        extra=extra,
    )


def _variant_sort_key(variant: Variant) -> tuple:
    arch_order = {"universal": 0, "x86_64": 1, "x86": 2}
    channel_order = {"stable": 0, "beta": 1}
    provider_order = {"Morphe": 0, "ReVanced": 1, "ReVanced Extended": 2}
    return (
        arch_order.get(variant.arch, 9),
        channel_order.get(variant.channel, 9),
        provider_order.get(variant.provider, 5),
        variant.provider.casefold(),
        variant.extra.casefold(),
        variant.filename.casefold(),
    )


def parse_revanced_assets(assets: list[Any]) -> list[AppEntry]:
    apps: dict[str, AppEntry] = {}
    for asset in assets or []:
        if not isinstance(asset, dict):
            continue
        variant = parse_revanced_asset(asset)
        if variant is None:
            continue
        entry = apps.get(variant.app)
        if entry is None:
            name = APP_NAMES.get(variant.app) or variant.app.replace("-", " ").title()
            entry = AppEntry(slug=variant.app, name=name)
            apps[variant.app] = entry
        entry.variants.append(variant)
    result = list(apps.values())
    for entry in result:
        entry.variants.sort(key=_variant_sort_key)
    result.sort(key=lambda item: item.name.casefold())
    return result


def fetch_revanced(force: bool = False) -> list[AppEntry]:
    if not force:
        cached = _cache_get("revanced")
        if isinstance(cached, list):
            return parse_revanced_assets(cached)
    data = net.fetch_json(REVANCED_ALL_API)
    if isinstance(data, dict):
        assets = data.get("assets") or []
        _cache_put("revanced", assets)
        return parse_revanced_assets(assets)
    if isinstance(data, list):
        # Certaines API renvoient la liste des releases.
        for release in data:
            if isinstance(release, dict) and release.get("tag_name") == "all":
                return parse_revanced_assets(release.get("assets") or [])
    raise net.NetError("Réponse GitHub invalide")


def recommended_variant(entry: AppEntry) -> Variant | None:
    """Meilleure variante : universelle stable en priorité."""
    return entry.variants[0] if entry.variants else None


__all__ = [
    "AppEntry",
    "MicroGRelease",
    "MicroGVariant",
    "Variant",
    "fetch_microg",
    "fetch_revanced",
    "parse_microg_release",
    "parse_revanced_assets",
    "recommended_variant",
]
