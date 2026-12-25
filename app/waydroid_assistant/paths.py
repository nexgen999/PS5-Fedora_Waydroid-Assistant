"""Chemins XDG, constantes et configuration de PS5 Fedora - Waydroid Assistant."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

APP_NAME = "PS5 Fedora - Waydroid Assistant"
APP_SHORT = "Waydroid Assistant"
APP_ID = "io.github.nexgen999.WaydroidAssistant"
APP_SLUG = "ps5-waydroid-assistant"
REPO_SLUG = "nexgen999/PS5-Fedora_Waydroid-Assistant"
BRANCH = "main"
REPO_URL = f"https://github.com/{REPO_SLUG}"
RAW_BASE = f"https://raw.githubusercontent.com/{REPO_SLUG}/{BRANCH}"
LATEST_RELEASE_API = f"https://api.github.com/repos/{REPO_SLUG}/releases/latest"
RELEASES_LIST_API = f"https://api.github.com/repos/{REPO_SLUG}/releases"
BRANCH_ARCHIVE = f"https://github.com/{REPO_SLUG}/archive/refs/heads/{BRANCH}.tar.gz"

APP_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = APP_DIR.parent
LANGS_DIR = APP_DIR / "langs"
ICONS_DIR = APP_DIR / "icons"


def _read_version() -> str:
    try:
        return (APP_DIR / "version.txt").read_text(encoding="utf-8").strip() or "0.0.0"
    except OSError:
        return "0.0.0"


APP_VERSION = _read_version()


def changelog_file(english: bool = False) -> Path:
    """Notes de version : CHANGELOG.en.md en anglais, sinon CHANGELOG.md."""
    names = ("CHANGELOG.en.md", "CHANGELOG.md") if english else ("CHANGELOG.md", "CHANGELOG.en.md")
    for base in (APP_DIR, REPO_DIR):
        for name in names:
            candidate = base / name
            if candidate.is_file():
                return candidate
    return APP_DIR / "CHANGELOG.md"


def _xdg(name: str, fallback: str) -> Path:
    value = os.environ.get(name, "").strip()
    return Path(value).expanduser() if value else Path(fallback).expanduser()


DATA_HOME = _xdg("XDG_DATA_HOME", "~/.local/share") / APP_SLUG
CONFIG_HOME = _xdg("XDG_CONFIG_HOME", "~/.config") / APP_SLUG
STATE_HOME = _xdg("XDG_STATE_HOME", "~/.local/state") / APP_SLUG
CACHE_HOME = _xdg("XDG_CACHE_HOME", "~/.cache") / APP_SLUG

CONFIG_FILE = CONFIG_HOME / "config.json"
ACTIVITY_FILE = CONFIG_HOME / "activity.json"
HISTORY_FILE = STATE_HOME / "history.log"
LAUNCH_LOG = STATE_HOME / "launch.log"
CACHE_FILE = CACHE_HOME / "catalog.json"

# Téléchargements locaux des APK (MicroG RE, ReVanced…) et leur index.
DOWNLOADS_DIR = DATA_HOME / "downloads"
DOWNLOADS_INDEX = DATA_HOME / "downloads.json"

# Stockage interne Android de Waydroid (visible par l'utilisateur).
ANDROID_ROOT = Path(
    os.environ.get("PS5WA_ANDROID_ROOT") or "~/.local/share/waydroid/data/media/0"
).expanduser()

# Point de montage par défaut pour voir les fichiers Android dans Nautilus.
DEFAULT_MOUNT_DIR = "~/Waydroid"

APPLICATIONS_DIR = _xdg("XDG_DATA_HOME", "~/.local/share") / "applications"

DEFAULT_CONFIG: dict[str, Any] = {
    "language": "fr",
    "language_chosen": False,
    "theme": "system",
    "accent": "system",
    "animations": True,
    "density": "comfortable",
    "terminal_open": True,
    "terminal_width": 430,
    "check_updates": True,
    "auto_update": True,
    "mount_dir": DEFAULT_MOUNT_DIR,
    "shared_mounts": [],
}


def ensure_dirs() -> None:
    for folder in (DATA_HOME, CONFIG_HOME, STATE_HOME, CACHE_HOME, DOWNLOADS_DIR):
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass


def load_config() -> dict[str, Any]:
    config = dict(DEFAULT_CONFIG)
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return config
    if isinstance(data, dict):
        config.update({key: value for key, value in data.items() if key in DEFAULT_CONFIG})
    return config


def save_config(config: dict[str, Any]) -> None:
    try:
        CONFIG_HOME.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


def mount_dir(config: dict[str, Any] | None = None) -> Path:
    """Dossier où monter les fichiers Android (``~/Waydroid`` par défaut)."""
    value = (config or {}).get("mount_dir") or DEFAULT_MOUNT_DIR
    return Path(str(value)).expanduser()
