"""Gestionnaire de téléchargements local pour les APK (MicroG RE, ReVanced…).

Les fichiers sont enregistrés dans ``~/.local/share/ps5-waydroid-assistant/downloads``
et indexés dans ``downloads.json``. Les téléchargements se font un par un dans
un thread dédié ; l'interface est prévenue par un écouteur (``listener``).
"""

from __future__ import annotations

import json
import re
import threading
import time
import urllib.error
import urllib.request
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

from . import paths
from .i18n import T
from .net import USER_AGENT

Listener = Callable[[str, "DownloadItem"], None]  # (événement, élément)
InstallCallback = Callable[["DownloadItem"], None]

_SAFE_NAME = re.compile(r"[^A-Za-z0-9._+() -]+")


def format_size(value: float) -> str:
    """Taille lisible : o, Ko, Mo, Go (unités traduites)."""
    keys = ("size.bytes", "size.kb", "size.mb", "size.gb", "size.tb")
    for index, key in enumerate(keys):
        unit = T(key)
        if value < 1024 or index == len(keys) - 1:
            return f"{value:.0f} {unit}" if index == 0 else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} {T(keys[-1])}"


@dataclass
class DownloadItem:
    id: str
    name: str
    url: str
    source: str = ""
    version: str = ""
    path: str = ""
    size: int = 0
    received: int = 0
    status: str = "queued"  # queued, downloading, done, error, cancelled
    added: float = 0.0
    error: str = ""

    @property
    def fraction(self) -> float:
        if self.status == "done":
            return 1.0
        if self.size > 0:
            return max(0.0, min(1.0, self.received / self.size))
        return 0.0


class _Cancelled(Exception):
    pass


class DownloadManager:
    def __init__(self, listener: Listener | None = None) -> None:
        self._lock = threading.Lock()
        self._listener = listener
        self._items: list[DownloadItem] = []
        self._callbacks: dict[str, InstallCallback] = {}
        self._cancelling: set[str] = set()
        self._worker: threading.Thread | None = None
        self._load()

    # ---------------------------------------------------------------- écoute

    def set_listener(self, listener: Listener | None) -> None:
        self._listener = listener

    def _notify(self, event: str, item: DownloadItem) -> None:
        callback = self._listener
        if callback is None:
            return
        try:
            callback(event, item)
        except Exception:  # noqa: BLE001 - un auditeur ne doit jamais bloquer
            pass

    # ---------------------------------------------------------------- lecture

    def items(self) -> list[DownloadItem]:
        with self._lock:
            return sorted(self._items, key=lambda item: item.added, reverse=True)

    def get(self, item_id: str) -> DownloadItem | None:
        with self._lock:
            return next((item for item in self._items if item.id == item_id), None)

    def active_count(self) -> int:
        with self._lock:
            return sum(1 for item in self._items if item.status in ("queued", "downloading"))

    def active_item(self) -> DownloadItem | None:
        with self._lock:
            for item in self._items:
                if item.status == "downloading":
                    return item
            for item in self._items:
                if item.status == "queued":
                    return item
        return None

    # ------------------------------------------------------------ persistance

    def _load(self) -> None:
        try:
            data = json.loads(paths.DOWNLOADS_INDEX.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = []
        if not isinstance(data, list):
            return
        for raw in data:
            if not isinstance(raw, dict):
                continue
            try:
                item = DownloadItem(
                    id=str(raw.get("id") or uuid.uuid4().hex[:10]),
                    name=str(raw.get("name") or "fichier.apk"),
                    url=str(raw.get("url") or ""),
                    source=str(raw.get("source") or ""),
                    version=str(raw.get("version") or ""),
                    path=str(raw.get("path") or ""),
                    size=int(raw.get("size") or 0),
                    received=int(raw.get("received") or 0),
                    status=str(raw.get("status") or "done"),
                    added=float(raw.get("added") or 0.0),
                    error=str(raw.get("error") or ""),
                )
            except (TypeError, ValueError):
                continue
            # Un fichier supprimé à la main ne figure plus dans la liste.
            if item.status == "done" and (not item.path or not Path(item.path).is_file()):
                continue
            if item.status in ("queued", "downloading"):
                item.status = "error"
                item.error = T("downloads.interrupted")
            self._items.append(item)

    def _save(self) -> None:
        try:
            paths.DATA_HOME.mkdir(parents=True, exist_ok=True)
            payload = [asdict(item) for item in self._items]
            paths.DOWNLOADS_INDEX.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass

    # -------------------------------------------------------------- fichiers

    def _unique_path(self, name: str) -> Path:
        cleaned = _SAFE_NAME.sub("_", Path(name).name).strip(". ") or "fichier.apk"
        if not cleaned.lower().endswith(".apk"):
            cleaned += ".apk"
        paths.DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)
        candidate = paths.DOWNLOADS_DIR / cleaned
        stem = candidate.stem
        suffix = candidate.suffix
        counter = 2
        with self._lock:
            taken = {item.path for item in self._items}
        while candidate.exists() or str(candidate) in taken:
            candidate = paths.DOWNLOADS_DIR / f"{stem} ({counter}){suffix}"
            counter += 1
        return candidate

    # ------------------------------------------------------------- actions

    def add(
        self,
        url: str,
        name: str,
        *,
        source: str = "",
        version: str = "",
        size: int = 0,
        auto_install: bool = False,
        callback: InstallCallback | None = None,
    ) -> DownloadItem:
        """Ajoute un téléchargement à la file ; renvoie l'élément créé."""
        item = DownloadItem(
            id=uuid.uuid4().hex[:10],
            name=Path(name).name or "fichier.apk",
            url=url,
            source=source,
            version=version,
            size=int(size or 0),
            added=time.time(),
            status="queued",
        )
        item.path = str(self._unique_path(name))
        if callback is not None or auto_install:
            self._callbacks[item.id] = callback  # callback fourni par la fenêtre
        self._items.append(item)
        self._save()
        self._notify("added", item)
        self._ensure_worker()
        return item

    def _ensure_worker(self) -> None:
        if self._worker is not None and self._worker.is_alive():
            return
        self._worker = threading.Thread(target=self._run_worker, daemon=True)
        self._worker.start()

    def _next_queued(self) -> DownloadItem | None:
        with self._lock:
            for item in sorted(self._items, key=lambda entry: entry.added):
                if item.status == "queued":
                    return item
        return None

    def _run_worker(self) -> None:
        while True:
            item = self._next_queued()
            if item is None:
                return
            with self._lock:
                item.status = "downloading"
                item.received = 0
                item.error = ""
                self._cancelling.discard(item.id)
            self._notify("start", item)
            try:
                self._download(item)
            except _Cancelled:
                with self._lock:
                    item.status = "cancelled"
                    item.error = ""
                    self._callbacks.pop(item.id, None)
                self._cleanup_part(item)
                self._save()
                self._notify("cancelled", item)
                continue
            except (urllib.error.URLError, OSError, ValueError) as exc:
                with self._lock:
                    item.status = "error"
                    item.error = str(exc)
                    self._callbacks.pop(item.id, None)
                self._cleanup_part(item)
                self._save()
                self._notify("error", item)
                continue
            with self._lock:
                item.status = "done"
                item.received = item.size or item.received
            self._save()
            self._notify("done", item)
            callback = self._callbacks.pop(item.id, None)
            if callback is not None:
                try:
                    callback(item)
                except Exception:  # noqa: BLE001
                    pass

    @staticmethod
    def _cleanup_part(item: DownloadItem) -> None:
        try:
            Path(item.path + ".part").unlink(missing_ok=True)
        except OSError:
            pass

    def _download(self, item: DownloadItem) -> None:
        destination = Path(item.path)
        temporary = destination.with_name(destination.name + ".part")
        request = urllib.request.Request(item.url, headers={"User-Agent": USER_AGENT})
        written = 0
        destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                try:
                    total = int(response.headers.get("Content-Length") or 0) or None
                except ValueError:
                    total = None
                if total and not item.size:
                    item.size = total
                with temporary.open("wb") as handle:
                    last_notify = 0.0
                    while True:
                        if item.id in self._cancelling:
                            raise _Cancelled()
                        chunk = response.read(128 * 1024)
                        if not chunk:
                            break
                        handle.write(chunk)
                        written += len(chunk)
                        item.received = written
                        now = time.monotonic()
                        if now - last_notify > 0.12:
                            last_notify = now
                            self._notify("progress", item)
            temporary.replace(destination)
            item.size = item.size or written
            item.received = written
        except _Cancelled:
            raise
        except Exception:
            self._cleanup_part(item)
            raise

    def cancel(self, item_id: str) -> None:
        with self._lock:
            item = next((entry for entry in self._items if entry.id == item_id), None)
            if item is None:
                return
            if item.status == "queued":
                item.status = "cancelled"
                self._callbacks.pop(item_id, None)
                self._notify("cancelled", item)
                return
            if item.status == "downloading":
                self._cancelling.add(item_id)

    def retry(self, item_id: str) -> DownloadItem | None:
        with self._lock:
            item = next((entry for entry in self._items if entry.id == item_id), None)
            if item is None or item.status == "downloading":
                return None
            item.status = "queued"
            item.received = 0
            item.error = ""
            item.added = time.time()
        self._save()
        self._notify("added", item)
        self._ensure_worker()
        return item

    def remove(self, item_id: str) -> bool:
        self.cancel(item_id)
        with self._lock:
            item = next((entry for entry in self._items if entry.id == item_id), None)
            if item is None:
                return False
            if item.status == "downloading":
                # Le thread de téléchargement retire l'élément après annulation.
                return False
            self._items.remove(item)
            self._callbacks.pop(item_id, None)
        if item.path:
            try:
                Path(item.path).unlink(missing_ok=True)
            except OSError:
                pass
        self._cleanup_part(item)
        self._save()
        self._notify("removed", item)
        return True

    def clear_finished(self) -> int:
        removed = 0
        with self._lock:
            keep: list[DownloadItem] = []
            for item in self._items:
                if item.status in ("done", "error", "cancelled"):
                    removed += 1
                    if item.path:
                        try:
                            Path(item.path).unlink(missing_ok=True)
                        except OSError:
                            pass
                else:
                    keep.append(item)
            self._items = keep
        self._save()
        return removed
