"""Téléchargements : file d'attente, barres de progression et APK locaux."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk, Pango  # noqa: E402

from .. import paths  # noqa: E402
from ..downloads import DownloadItem, format_size  # noqa: E402
from ..i18n import T  # noqa: E402
from . import common  # noqa: E402


def _active_subtitle(item: DownloadItem) -> str:
    source = item.source or T("downloads.source_apk")
    percent = int(item.fraction * 100)
    if item.size:
        return T(
            "downloads.sub_active",
            source=source,
            received=format_size(item.received),
            total=format_size(item.size),
            percent=percent,
        )
    return T("downloads.sub_active_unknown", source=source, received=format_size(item.received))


def build(window) -> Adw.NavigationPage:
    box = common.column()
    items = window.downloads.items()
    active = [item for item in items if item.status in ("queued", "downloading")]
    done = [item for item in items if item.status == "done"]
    failed = [item for item in items if item.status in ("error", "cancelled")]

    # ------------------------------------------------------------- dossier local
    folder_group = common.group(T("downloads.folder_group"), T("downloads.folder_desc"))
    folder_row = common.row(T("downloads.folder_title"), str(paths.DOWNLOADS_DIR), "folder-download-symbolic")
    folder_row.add_suffix(
        common.text_button(
            T("downloads.open_folder"),
            lambda: common.open_folder(paths.DOWNLOADS_DIR),
            icon="folder-open-symbolic",
        )
    )
    if items:
        folder_row.add_suffix(
            common.text_button(
                T("downloads.clear_all"),
                lambda: _clear_all(window),
                destructive=True,
            )
        )
    folder_group.add(folder_row)
    common.add(box, folder_group)

    # ------------------------------------------------------------------- en cours
    rows: dict[str, dict[str, Gtk.Widget]] = {}
    if active:
        heading = Gtk.Label(label=T("downloads.active_group"), xalign=0, use_markup=False)
        heading.add_css_class("title-4")
        heading.set_margin_start(18)
        heading.set_margin_end(18)
        box.append(heading)
        cards = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        cards.set_margin_start(18)
        cards.set_margin_end(18)
        for item in active:
            cards.append(_active_card(window, item, rows))
        box.append(cards)

    # ------------------------------------------------------------------ terminés
    if done:
        done_group = common.group(T("downloads.done_group"), T("downloads.done_desc"))
        for item in done:
            date = datetime.fromtimestamp(item.added).strftime("%d/%m/%Y %H:%M") if item.added else ""
            subtitle = T(
                "downloads.done_sub",
                source=item.source or T("downloads.source_apk"),
                size=format_size(item.size),
                date=date,
            )
            if item.version:
                subtitle = f"{item.version} · {subtitle}"
            item_row = common.row(item.name, subtitle, "package-x-generic-symbolic")
            item_row.add_suffix(
                common.text_button(
                    T("action.install"),
                    lambda item=item: _install(window, item),
                    suggested=True,
                    icon="system-software-install-symbolic",
                )
            )
            item_row.add_suffix(
                common.suffix_button(
                    "user-trash-symbolic",
                    T("downloads.delete"),
                    lambda item=item: _ask_delete(window, item),
                    destructive=True,
                )
            )
            done_group.add(item_row)
        common.add(box, done_group)

    if failed:
        failed_group = common.group(T("downloads.failed_group"), T("downloads.failed_desc"))
        for item in failed:
            subtitle = item.error or T("downloads.cancelled")
            item_row = common.row(item.name, subtitle, "dialog-warning-symbolic")
            item_row.add_suffix(
                common.suffix_button(
                    "view-refresh-symbolic",
                    T("downloads.retry"),
                    lambda item=item: _retry(window, item),
                    suggested=True,
                )
            )
            item_row.add_suffix(
                common.suffix_button(
                    "user-trash-symbolic",
                    T("downloads.delete"),
                    lambda item=item: _ask_delete(window, item),
                    destructive=True,
                )
            )
            failed_group.add(item_row)
        common.add(box, failed_group)

    if not items:
        empty = common.empty_state(
            "folder-download-symbolic", T("downloads.empty_title"), T("downloads.empty_sub")
        )
        box.append(empty)

    # ------------------------------------------------------- mise à jour en direct
    def on_event(event: str, item: DownloadItem) -> None:
        if window.active_section != "downloads":
            return
        if event == "progress":
            ui = rows.get(item.id)
            if ui is None:
                return
            bar = ui.get("bar")
            sub = ui.get("sub")
            pill = ui.get("pill")
            try:
                if bar is not None and bar.get_parent() is not None:
                    bar.set_fraction(item.fraction)
                if sub is not None and sub.get_parent() is not None:
                    sub.set_label(_active_subtitle(item))
                if pill is not None and pill.get_parent() is not None:
                    pill.set_label(f"{int(item.fraction * 100)} %")
            except (AttributeError, TypeError):
                pass
            return
        if event in ("added", "start", "done", "error", "cancelled", "removed"):
            window.refresh_section()

    window.download_ui_callbacks[:] = [on_event]
    return common.page(window, T("section.downloads"), common.scroller(box), refresh=window.refresh_section)


def _active_card(window, item: DownloadItem, rows: dict) -> Gtk.Widget:
    card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    card.add_css_class("wda-download-card")

    top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    title = Gtk.Label(label=item.name, xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END, use_markup=False)
    title.add_css_class("heading")
    top.append(title)
    status_pill = common.pill(T(f"downloads.status.{item.status}"), "accent" if item.status == "downloading" else "muted")
    top.append(status_pill)

    def cancel() -> None:
        window.downloads.cancel(item.id)

    cancel_button = common.suffix_button("process-stop-symbolic", T("terminal.stop"), cancel)
    top.append(cancel_button)
    card.append(top)

    sub = Gtk.Label(label=_active_subtitle(item), xalign=0, wrap=True, css_classes=["caption", "dim-label"], use_markup=False)
    card.append(sub)

    bar = Gtk.ProgressBar(fraction=item.fraction, hexpand=True)
    bar.add_css_class("wda-progress-row")
    bar.set_show_text(False)
    card.append(bar)

    if item.status == "downloading":
        rows[item.id] = {"bar": bar, "sub": sub}
    return card


def _install(window, item: DownloadItem) -> None:
    path = Path(item.path)
    if not path.is_file():
        window.toast(T("downloads.missing_file"))
        window.refresh_section()
        return
    window.install_apk(path)


def _ask_delete(window, item: DownloadItem) -> None:
    def go() -> None:
        if window.downloads.remove(item.id):
            window.refresh_section()

    common.confirm(
        window,
        T("downloads.delete_title"),
        T("downloads.delete_body", name=item.name),
        T("downloads.delete"),
        go,
    )


def _retry(window, item: DownloadItem) -> None:
    if window.downloads.retry(item.id) is not None:
        window.refresh_section()


def _clear_all(window) -> None:
    def go() -> None:
        window.downloads.clear_finished()
        window.refresh_section()

    common.confirm(
        window,
        T("downloads.clear_title"),
        T("downloads.clear_body"),
        T("downloads.clear_all"),
        go,
    )
