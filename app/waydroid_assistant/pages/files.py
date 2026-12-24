"""Fichiers Android : mini explorateur et montage dans l'explorateur Fedora."""

from __future__ import annotations

import os
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw  # noqa: E402

from .. import paths, waydroid  # noqa: E402
from ..downloads import format_size  # noqa: E402
from ..i18n import T  # noqa: E402
from . import common  # noqa: E402

MAX_ENTRIES = 600


def _icon_for(name: str) -> str:
    lowered = name.lower()
    if lowered.endswith((".apk", ".apks", ".xapk")):
        return "package-x-generic-symbolic"
    if lowered.endswith((".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp")):
        return "image-x-generic-symbolic"
    if lowered.endswith((".mp3", ".ogg", ".flac", ".wav", ".m4a", ".opus")):
        return "audio-x-generic-symbolic"
    if lowered.endswith((".mp4", ".mkv", ".webm", ".avi", ".mov", ".3gp")):
        return "video-x-generic-symbolic"
    return "text-x-generic-symbolic"


def _safe_relative(root: Path, relative: str) -> tuple[Path, str]:
    """Chemin sûr dans le stockage Android (jamais en dehors de la racine)."""
    root_resolved = root.resolve()
    candidate = (root_resolved / relative).resolve() if relative else root_resolved
    try:
        candidate.relative_to(root_resolved)
    except ValueError:
        candidate = root_resolved
    rel = "" if candidate == root_resolved else str(candidate.relative_to(root_resolved))
    return candidate, rel


def _list_entries(folder: Path) -> tuple[list[tuple[str, bool, int]], bool]:
    entries: list[tuple[str, bool, int]] = []
    try:
        with os.scandir(folder) as iterator:
            for entry in iterator:
                if entry.name.startswith("."):
                    continue
                try:
                    is_dir = entry.is_dir()
                    size = 0 if is_dir else entry.stat().st_size
                except OSError:
                    continue
                entries.append((entry.name, is_dir, size))
    except OSError:
        return [], False
    entries.sort(key=lambda item: (not item[1], item[0].casefold()))
    truncated = len(entries) > MAX_ENTRIES
    return entries[:MAX_ENTRIES], truncated


def _readable(folder: Path) -> bool:
    """Vrai si le dossier est lisible par l'utilisateur courant."""
    try:
        return folder.is_dir() and os.access(folder, os.R_OK | os.X_OK)
    except OSError:
        return False


def _storage_base(window) -> Path | None:
    """Dossier lisible du stockage Android : source directe, ou montage bindfs."""
    root = paths.ANDROID_ROOT
    if _readable(root):
        return root
    mount_point = paths.mount_dir(window.config)
    mounted = window.runner.capture(waydroid.mountpoint_check(mount_point), timeout=6)[0]
    if mounted and _readable(mount_point):
        return mount_point
    return None


def build(window) -> Adw.NavigationPage:
    root = paths.ANDROID_ROOT
    box = common.column()
    mount_point = paths.mount_dir(window.config)
    mounted = window.runner.capture(waydroid.mountpoint_check(mount_point), timeout=6)[0]
    base = _storage_base(window)
    if base is not None:
        current, relative = _safe_relative(base, window.files_relative)
    else:
        current, relative = root, ""
    window.files_relative = relative

    # ------------------------------------------------------------- dossier Android
    folder_group = common.group(T("files.group"), T("files.group_desc"))
    shown = base if base is not None else root
    root_row = common.row(T("files.root_title"), str(shown), "folder-symbolic")
    if base is not None:
        root_row.add_suffix(
            common.text_button(
                T("files.open_fedora"),
                lambda target=base: common.open_folder(target),
                icon="folder-open-symbolic",
            )
        )
    else:
        root_row.add_suffix(common.pill(T("files.not_accessible"), "muted"))
    folder_group.add(root_row)

    mount_row = common.row(
        T("files.mount_title"),
        T(
            "files.mount_state_on" if mounted else "files.mount_state_off",
            path=str(mount_point),
        ),
        "drive-harddisk-symbolic",
    )
    if mounted:
        mount_row.add_suffix(
            common.text_button(
                T("files.open_mounted"),
                lambda: common.open_folder(mount_point),
                icon="folder-open-symbolic",
                suggested=True,
            )
        )
        mount_row.add_suffix(
            common.text_button(
                T("files.unmount"),
                lambda: _unmount(window, mount_point),
                destructive=True,
            )
        )
        mount_row.add_suffix(common.pill(T("files.mounted"), "ok"))
    else:
        mount_row.add_suffix(
            common.text_button(
                T("files.mount"),
                lambda: _mount(window, root, mount_point),
                suggested=True,
            )
        )
        mount_row.add_suffix(common.pill(T("files.not_mounted"), "muted"))
    folder_group.add(mount_row)
    folder_group.add(common.row(T("files.mount_note_title"), T("files.mount_note"), "dialog-information-symbolic"))
    common.add(box, folder_group)
    common.add(box, _share_group(window, root))

    if base is None:
        # Le stockage existe souvent mais appartient à root : l'utilisateur ne
        # peut ni le lire ni l'ouvrir sans mot de passe. Le montage bindfs règle ça.
        box.append(common.notice("dialog-warning-symbolic", T("files.restricted_notice", path=str(root))))
        box.append(
            common.empty_state("folder-symbolic", T("files.restricted_title"), T("files.restricted_sub"))
        )
        return common.page(window, T("section.files"), common.scroller(box), refresh=window.refresh_section)

    # ------------------------------------------------------------------ explorateur
    explorer_group = common.group(T("files.explorer_group"), T("files.explorer_desc"))
    display_path = "/" + relative if relative else "/"
    crumb = common.row(display_path, str(current), "folder-open-symbolic")
    up_button = common.suffix_button(
        "go-up-symbolic",
        T("files.up"),
        lambda: _enter(window, relative, ".."),
    )
    up_button.set_sensitive(bool(relative))
    crumb.add_suffix(up_button)
    crumb.add_suffix(
        common.suffix_button(
            "view-refresh-symbolic",
            T("action.refresh"),
            lambda: window.refresh_section(),
        )
    )
    explorer_group.add(crumb)

    entries, truncated = _list_entries(current)
    if not entries:
        explorer_group.add(common.row(T("files.empty_folder"), T("files.empty_folder_sub"), "folder-symbolic"))
    for name, is_dir, size in entries:
        if is_dir:
            child_relative = f"{relative}/{name}" if relative else name
            explorer_group.add(
                common.row(
                    name,
                    T("files.folder_sub"),
                    "folder-symbolic",
                    activatable=True,
                    callback=lambda rel=child_relative: _enter(window, rel, ""),
                )
            )
        else:
            file_path = current / name
            file_row = common.row(name, format_size(size), _icon_for(name))
            file_row.set_activatable(True)
            file_row.connect("activated", lambda *_args, path=file_path: common.open_url(path.as_uri()))
            if name.lower().endswith((".apk", ".apks", ".xapk")):
                file_row.add_suffix(
                    common.suffix_button(
                        "system-software-install-symbolic",
                        T("action.install"),
                        lambda path=file_path: window.install_apk(path),
                        suggested=True,
                    )
                )
            file_row.add_suffix(
                common.suffix_button(
                    "folder-open-symbolic",
                    T("files.reveal"),
                    lambda folder=current: common.open_folder(folder),
                )
            )
            explorer_group.add(file_row)
    if truncated:
        explorer_group.add(common.row(T("files.truncated_title"), T("files.truncated_sub", count=MAX_ENTRIES), "dialog-information-symbolic"))
    common.add(box, explorer_group)

    return common.page(window, T("section.files"), common.scroller(box), refresh=window.refresh_section)


def _enter(window, relative: str, target: str) -> None:
    storage = _storage_base(window)
    if storage is None:
        window.refresh_section()
        return
    root = storage.resolve()
    base = (root / relative).resolve() if relative else root
    new_path = (base / target).resolve() if target else (root / relative).resolve()
    try:
        new_path.relative_to(root)
    except ValueError:
        return
    window.files_relative = "" if new_path == root else str(new_path.relative_to(root))
    window.refresh_section()


SHARE_PRESETS = (
    ("~/Downloads", "Download", "files.share_downloads"),
    ("~/Pictures", "Pictures", "files.share_pictures"),
    ("~/Music", "Music", "files.share_music"),
    ("~/Videos", "Movies", "files.share_videos"),
    ("~/Documents", "Documents", "files.share_documents"),
)


def _pretty_home(text: str) -> str:
    home = str(Path.home())
    return "~" + text[len(home):] if text.startswith(home) else text


def _share_group(window, root: Path) -> Adw.PreferencesGroup:
    """Partage de dossiers Fedora dans le stockage Android (documentation Waydroid)."""
    group = common.group(T("files.share_group"), T("files.share_desc"))
    selected = {"index": 0}
    row = common.row(T("files.share_title"), T("files.share_row_sub"), "folder-symbolic")
    labels = [T(key) for _source, _target, key in SHARE_PRESETS]
    row.add_suffix(common.dropdown(labels, 0, lambda index: selected.__setitem__("index", index)))

    def share() -> None:
        index = selected["index"]
        if not 0 <= index < len(SHARE_PRESETS):
            return
        source_text, target_name, _key = SHARE_PRESETS[index]
        source = Path(source_text).expanduser()
        target = root / target_name
        if not source.is_dir():
            window.toast(T("files.share_source_missing", path=str(source)))
            return

        def done(result) -> None:
            if not result.ok:
                return
            shares = [dict(item) for item in (window.config.get("shared_mounts") or []) if isinstance(item, dict)]
            entry = {"source": str(source), "target": target_name}
            if entry not in shares:
                shares.append(entry)
            window.set_config("shared_mounts", shares)
            window.refresh_current()

        window.exec(
            waydroid.mount_script(source, target),
            root=True,
            title=T("files.share_title"),
            success_message=T("files.share_mounted", target=target_name),
            on_done=done,
            record=True,
        )

    row.add_suffix(common.text_button(T("files.share_mount"), share, suggested=True))
    group.add(row)

    saved = [
        item
        for item in (window.config.get("shared_mounts") or [])
        if isinstance(item, dict) and item.get("source") and item.get("target")
    ]
    active = [
        item
        for item in saved
        if window.runner.capture(waydroid.mountpoint_check(root / str(item["target"])), timeout=6)[0]
    ]
    if len(active) != len(saved):
        window.set_config("shared_mounts", active)
    for item in active:
        target_name = str(item["target"])
        target = root / target_name
        share_row = common.row(
            f"{_pretty_home(str(item['source']))} → /sdcard/{target_name}",
            T("files.share_active"),
            "folder-symbolic",
        )
        share_row.add_suffix(common.pill(T("files.mounted"), "ok"))

        def unmount_share(target: Path = target, entry: dict = dict(item)) -> None:
            def done(result) -> None:
                if not result.ok:
                    return
                current = [
                    dict(saved_item)
                    for saved_item in (window.config.get("shared_mounts") or [])
                    if isinstance(saved_item, dict) and saved_item != entry
                ]
                window.set_config("shared_mounts", current)
                window.refresh_current()

            window.exec(
                waydroid.umount_argv(target),
                root=True,
                title=T("files.unmount"),
                success_message=T("files.share_unmounted"),
                on_done=done,
            )

        share_row.add_suffix(common.text_button(T("files.unmount"), unmount_share, destructive=True))
        group.add(share_row)
    group.add(common.row(T("files.share_note_title"), T("files.share_note"), "dialog-information-symbolic"))
    return group


def _mount(window, android_root: Path, mount_point: Path) -> None:
    window.exec(
        waydroid.mount_script(android_root, mount_point, uid=os.getuid()),
        root=True,
        title=T("files.mount_title"),
        success_message=T("files.mounted_toast", path=str(mount_point)),
        on_done=lambda _result: window.refresh_current(),
        record=True,
    )


def _unmount(window, mount_point: Path) -> None:
    window.exec(
        waydroid.umount_argv(mount_point),
        root=True,
        title=T("files.unmount"),
        success_message=T("files.unmounted_toast", path=str(mount_point)),
        on_done=lambda _result: window.refresh_current(),
    )
