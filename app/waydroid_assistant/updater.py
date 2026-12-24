"""Mise à jour automatique de l'application depuis les releases GitHub."""

from __future__ import annotations

import base64
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import net, paths, runner
from .i18n import _L

VERSION_URL = f"{paths.RAW_BASE}/app/version.txt"
# API GitHub : contenu non mis en cache (raw.githubusercontent.com garde un cache
# de 5 minutes), utile juste après une publication.
VERSION_API_URL = f"https://api.github.com/repos/{paths.REPO_SLUG}/contents/app/version.txt"
LogFn = Callable[[str, str], None]


@dataclass
class AppUpdate:
    available: bool = False
    version: str = ""
    notes_url: str = ""
    error: str = ""


def parse_version(text: str) -> tuple[int, ...]:
    cleaned = text.strip().lstrip("vV")
    parts: list[int] = []
    for chunk in cleaned.replace("-", ".").split("."):
        digits = "".join(char for char in chunk if char.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts) if parts else (0,)


def _latest_release() -> dict | None:
    data = net.fetch_json(paths.LATEST_RELEASE_API)
    return data if isinstance(data, dict) and not data.get("draft") else None


def _release_version(release: dict | None) -> str:
    if not release:
        return ""
    tag = str(release.get("tag_name") or "")
    return tag.lstrip("vV") if tag[:1] in ("v", "V") else ""


def _branch_version() -> str:
    """Version de la branche main : fichier brut et API GitHub (la plus récente)."""
    candidates: list[str] = []
    try:
        candidates.append(net.fetch_text(VERSION_URL).strip())
    except net.NetError:
        pass
    try:
        data = net.fetch_json(VERSION_API_URL)
        if isinstance(data, dict) and data.get("content"):
            decoded = base64.b64decode(str(data["content"])).decode("utf-8", errors="replace")
            candidates.append(decoded.strip())
    except (net.NetError, ValueError):
        pass
    valid = [value for value in candidates if value]
    return max(valid, key=parse_version) if valid else ""


def check() -> AppUpdate:
    """Compare la version installée à la dernière version publiée."""
    release: dict | None = None
    error = ""
    try:
        release = _latest_release()
    except net.NetError as exc:
        error = str(exc)

    version = _release_version(release)
    notes_url = str((release or {}).get("html_url") or "")

    # La branche main peut être en avance sur la dernière release.
    branch = _branch_version()
    if parse_version(branch) > parse_version(version):
        version = branch
        notes_url = f"{paths.REPO_URL}/blob/{paths.BRANCH}/CHANGELOG.md"

    if not version:
        return AppUpdate(error=error or _L("Aucune version publiée.", "No published version."))
    return AppUpdate(
        available=parse_version(version) > parse_version(paths.APP_VERSION),
        version=version,
        notes_url=notes_url,
    )


def _release_asset(release: dict | None) -> str:
    for asset in (release or {}).get("assets") or []:
        if isinstance(asset, dict) and str(asset.get("name") or "").endswith(".tar.gz"):
            return str(asset.get("browser_download_url") or "")
    return ""


def apply(on_log: LogFn, progress=None) -> tuple[bool, str]:
    """Télécharge la dernière version et l'installe dans /opt (une seule élévation)."""
    on_log(_L("Recherche de la dernière version…", "Looking for the latest version…"), "info")
    try:
        release = _latest_release()
    except net.NetError:
        release = None
    url = _release_asset(release) or paths.BRANCH_ARCHIVE

    with tempfile.TemporaryDirectory(prefix="ps5-waydroid-update-") as temporary:
        archive = Path(temporary) / "update.tar.gz"
        try:
            net.download(url, archive, progress=progress)
        except net.NetError as exc:
            return False, str(exc)
        on_log(_L("Extraction de l'archive…", "Extracting the archive…"), "info")
        try:
            with tarfile.open(archive) as bundle:
                try:
                    bundle.extractall(temporary, filter="data")
                except TypeError:
                    bundle.extractall(temporary)
        except (OSError, tarfile.TarError) as exc:
            return False, str(exc)

        candidates = [path for path in Path(temporary).rglob("app/install.sh")]
        if not candidates:
            return False, _L("Archive d'installation invalide.", "Invalid installation archive.")
        script = candidates[0]
        source = script.parent
        on_log(
            _L(
                "Installation de la nouvelle version dans /opt/ps5-waydroid-assistant…",
                "Installing the new version into /opt/ps5-waydroid-assistant…",
            ),
            "info",
        )
        argv = [*runner.elevation_prefix(), "bash", str(script), "--source", str(source)]
        result = runner.Runner(_journal_from(on_log)).run(argv)
        if not result.ok:
            return False, _L(
                "La mise à jour a échoué. Consulte le terminal pour le détail.",
                "Update failed. See the terminal for details.",
            )
    return True, _L("Mise à jour terminée.", "Update complete.")


def relaunch(extra_args: list[str] | None = None) -> bool:
    """Relance l'application installée dans un nouveau processus."""
    launcher = shutil.which(paths.APP_SLUG) or str(paths.APP_DIR / paths.APP_SLUG)
    if not Path(launcher).is_file():
        return False
    args = [launcher, *(extra_args or [])]
    if launcher.endswith(".py") or not shutil.which(paths.APP_SLUG):
        args = [sys.executable, launcher, *(extra_args or [])]
    try:
        subprocess.Popen(
            args,
            start_new_session=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )
    except OSError:
        return False
    return True


def uninstall_self(on_log: LogFn) -> tuple[bool, str]:
    script = paths.APP_DIR / "install.sh"
    if not script.is_file():
        return False, _L("install.sh introuvable.", "install.sh not found.")
    argv = [*runner.elevation_prefix(), "bash", str(script), "--uninstall"]
    result = runner.Runner(_journal_from(on_log)).run(argv)
    if not result.ok:
        return False, _L("La désinstallation a échoué.", "Uninstallation failed.")
    return True, _L("Waydroid Assistant a été désinstallé.", "Waydroid Assistant was uninstalled.")


def _journal_from(on_log: LogFn):
    from .runner import Journal

    journal = Journal()
    journal.add_listener(lambda line, tag: on_log(line, tag))
    return journal
