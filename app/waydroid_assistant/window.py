"""Fenêtre principale : barre latérale, navigation, terminal, tâches et MAJ."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Gdk", "4.0")

from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

from . import i18n, paths, updater, waydroid  # noqa: E402
from .downloads import DownloadManager, DownloadItem, format_size  # noqa: E402
from .i18n import T  # noqa: E402
from .runner import Journal, Result, Runner, display_command  # noqa: E402
from .sections import SECTIONS  # noqa: E402
from .terminal import TerminalPane  # noqa: E402


def _default_window_size() -> tuple[int, int]:
    """Fenêtre 16:9 dimensionnée pour l'écran (≈ 1280×720 sur un écran 1080p)."""
    try:
        display = Gdk.Display.get_default()
        monitor = display.get_monitors().get_item(0) if display is not None else None
        if monitor is not None:
            area = monitor.get_workarea()
            width = min(max(1200, int(area.width * 0.94)), 1800, area.width)
            height = int(width * 9 / 16)
            limit = int(area.height * 0.92)
            if height > limit:
                height = limit
                width = min(int(height * 16 / 9), area.width)
            return width, height
    except (AttributeError, TypeError):
        pass
    return 1360, 780


class MainWindow(Adw.ApplicationWindow):
    def __init__(
        self,
        application,
        config: dict,
        theme,
        initial_page: str | None = None,
        update_enabled: bool = True,
    ) -> None:
        width, height = _default_window_size()
        super().__init__(
            application=application,
            title=paths.APP_NAME,
            default_width=width,
            default_height=height,
        )
        self.config = config
        self.theme = theme
        self.update_enabled = update_enabled
        self.journal = Journal()
        self.runner = Runner(self.journal)
        self.downloads = DownloadManager(self._download_event_thread)
        self.download_ui_callbacks: list[Callable[[str, DownloadItem], None]] = []
        self.busy = False
        self.active_section = "home"
        self.sidebar_rows: dict[str, Adw.ActionRow] = {}
        self.terminal_buttons: list[Gtk.ToggleButton] = []
        self.update_buttons: list[Gtk.Button] = []
        self.app_update = updater.AppUpdate()
        self._auto_update_started = False
        self._state_cache: tuple[float, dict] = (0.0, {})
        self.files_relative = ""
        self.activity: list[dict[str, str]] = self._load_activity()
        self._syncing_terminal = False
        self._placing = False
        self._settled = False
        self._last_paned_width = -1
        self._terminal_open = bool(config.get("terminal_open", True))
        self._terminal_width = int(config.get("terminal_width") or 430)
        self._terminal_width = max(280, min(900, self._terminal_width))

        self.spinner = Gtk.Spinner(valign=Gtk.Align.CENTER, visible=False)
        self.global_bar = Gtk.ProgressBar(visible=False, hexpand=True)
        self.global_label = Gtk.Label(
            label="", xalign=0, ellipsize=Pango.EllipsizeMode.END, visible=False, css_classes=["caption", "dim-label"]
        )
        self.terminal_pane = TerminalPane(self)
        self.overlay = Adw.ToastOverlay()
        self.split = Adw.NavigationSplitView()
        self.split.set_min_sidebar_width(205)
        self.split.set_max_sidebar_width(275)

        breakpoint = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 720sp"))
        breakpoint.add_setter(self.split, "collapsed", True)
        self.add_breakpoint(breakpoint)

        self.split.set_sidebar(self._build_sidebar())
        self.split.set_content(self._build_content())
        self.overlay.set_child(self.split)
        self.set_content(self.overlay)

        self.terminal_pane.set_visible(self._terminal_open)
        section = initial_page if initial_page in {item.id for item in SECTIONS} else "home"
        self._select_section(section)
        self._sync_terminal_buttons()
        GLib.timeout_add(200, self._place_paned)
        self.connect("map", self._on_map)
        self.apply_density()
        self.connect("close-request", self._on_window_close)
        if self.update_enabled and bool(config.get("check_updates", True)):
            self._check_updates_in_background()

    # ------------------------------------------------------------------ sidebar

    def _build_sidebar(self) -> Adw.NavigationPage:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        header = Adw.HeaderBar()
        header.set_show_end_title_buttons(False)
        header.set_show_start_title_buttons(False)

        brand = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, valign=Gtk.Align.CENTER)
        logo_file = paths.ICONS_DIR / "128" / f"{paths.APP_SLUG}.png"
        if logo_file.is_file():
            logo = Gtk.Image.new_from_file(str(logo_file))
            logo.set_pixel_size(24)
            brand.append(logo)
        self.header_title = Gtk.Label(label=paths.APP_SHORT, css_classes=["title"], use_markup=False)
        brand.append(self.header_title)
        header.set_title_widget(brand)
        header.pack_start(self.spinner)
        box.append(header)

        self.sidebar_list = Gtk.ListBox(css_classes=["navigation-sidebar"])
        self.sidebar_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.sidebar_list.connect("row-activated", self._on_row_activated)

        previous_group = 1
        for section in SECTIONS:
            row = Adw.ActionRow(title=T(section.label_key), activatable=True, use_markup=False)
            if section.group != previous_group:
                # Espace entre les groupes (Accueil / modules / À propos).
                row.set_margin_top(12)
                previous_group = section.group
            row.add_prefix(Gtk.Image.new_from_icon_name(section.icon))
            row.section_id = section.id  # type: ignore[attr-defined]
            row.label_key = section.label_key  # type: ignore[attr-defined]
            self.sidebar_rows[section.id] = row
            self.sidebar_list.append(row)

        scroll = Gtk.ScrolledWindow(child=self.sidebar_list, hexpand=True, vexpand=True)
        box.append(scroll)
        return Adw.NavigationPage(child=box, title=paths.APP_NAME)

    def _on_row_activated(self, _list_box, row: Gtk.ListBoxRow) -> None:
        section_id = getattr(row, "section_id", None)
        if section_id:
            self._select_section(section_id)
            self.split.set_show_content(True)

    # ------------------------------------------------------------------ content

    def _build_content(self) -> Adw.NavigationPage:
        self.nav = Adw.NavigationView()
        # Barre de progression visible en haut du contenu, même terminal fermé.
        self.global_progress = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, visible=False)
        self.global_progress.add_css_class("wda-global-progress")
        self.global_progress.append(self.global_bar)
        self.global_progress.append(self.global_label)
        start_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True, vexpand=True)
        start_box.append(self.global_progress)
        start_box.append(self.nav)
        self.nav.set_vexpand(True)
        self.paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL, hexpand=True, vexpand=True)
        self.paned.set_start_child(start_box)
        self.paned.set_end_child(self.terminal_pane)
        self.paned.set_resize_start_child(True)
        self.paned.set_shrink_start_child(False)
        self.paned.set_resize_end_child(False)
        self.paned.set_shrink_end_child(False)
        self.paned.connect("notify::position", self._on_paned_position)
        return Adw.NavigationPage(child=self.paned, title=paths.APP_NAME)

    # ------------------------------------------------------------- en-tête haut

    def header_widgets(self) -> list[Gtk.Widget]:
        """Icônes en haut de chaque page : changelog, version, mise à jour.

        L'ordre de ``pack_end`` va de droite à gauche : on renvoie donc
        [changelog, version, mise à jour] pour obtenir, de gauche à droite :
        changelog · version · mise à jour.
        """
        changelog_button = Gtk.Button(
            icon_name="document-open-recent-symbolic",
            tooltip_text=T("changelog.open"),
            valign=Gtk.Align.CENTER,
            css_classes=["flat"],
        )
        changelog_button.connect("clicked", lambda *_: self.open_changelog())

        version = Gtk.Label(
            label=f"v{paths.APP_VERSION}",
            valign=Gtk.Align.CENTER,
            tooltip_text=T("header.version_tip", version=paths.APP_VERSION),
            use_markup=False,
        )
        version.add_css_class("wda-version-pill")

        update_button = Gtk.Button(
            icon_name="view-refresh-symbolic",
            valign=Gtk.Align.CENTER,
            css_classes=["flat", "wda-update-button"],
        )
        update_button.connect("clicked", lambda *_: self.on_update_clicked())
        self.update_buttons.append(update_button)
        self._style_update_button(update_button)
        return [changelog_button, version, update_button]

    def _style_update_button(self, button: Gtk.Button) -> None:
        try:
            if self.app_update.available:
                button.add_css_class("wda-update-available")
                button.set_tooltip_text(
                    T("header.update_available", version=self.app_update.version)
                )
            else:
                button.remove_css_class("wda-update-available")
                button.set_tooltip_text(T("header.update_check"))
        except (AttributeError, TypeError):
            pass

    def _sync_update_buttons(self) -> None:
        alive: list[Gtk.Button] = []
        for button in self.update_buttons:
            try:
                if button.get_parent() is not None:
                    self._style_update_button(button)
                    alive.append(button)
            except (AttributeError, TypeError):
                pass
        self.update_buttons = alive

    def on_update_clicked(self) -> None:
        """Clic sur l'icône de mise à jour : installe la MAJ tout de suite, ou la vérifie."""
        if self.app_update.available and self.app_update.version:
            self.update_app()
        else:
            self.check_app_update()

    # ----------------------------------------------------------------- terminal

    def make_terminal_button(self) -> Gtk.ToggleButton:
        button = Gtk.ToggleButton(
            icon_name="utilities-terminal-symbolic",
            tooltip_text=T("terminal.toggle"),
            valign=Gtk.Align.CENTER,
        )
        button.add_css_class("flat")
        button.set_active(self._terminal_open)
        button.connect("toggled", self._on_terminal_button_toggled)
        self.terminal_buttons.append(button)
        return button

    def _on_terminal_button_toggled(self, button: Gtk.ToggleButton) -> None:
        if self._syncing_terminal:
            return
        self.set_terminal_visible(button.get_active())

    def _sync_terminal_buttons(self) -> None:
        self._syncing_terminal = True
        alive: list[Gtk.ToggleButton] = []
        for button in self.terminal_buttons:
            try:
                if button.get_parent() is not None:
                    button.set_active(self._terminal_open)
                    alive.append(button)
            except (AttributeError, TypeError):
                pass
        self.terminal_buttons = alive
        self._syncing_terminal = False

    def set_terminal_visible(self, visible: bool) -> None:
        self._terminal_open = bool(visible)
        self.terminal_pane.set_visible(self._terminal_open)
        if self._terminal_open:
            self._last_paned_width = -1
            GLib.timeout_add(120, self._place_paned)
        self.config["terminal_open"] = self._terminal_open
        paths.save_config(self.config)
        self._sync_terminal_buttons()

    def _place_paned(self) -> bool:
        """Place la poignée pour donner ``terminal_width`` au terminal."""
        width = self.paned.get_width()
        if width <= 1 or width != self._last_paned_width:
            self._last_paned_width = width
            return True
        if self._terminal_open:
            self._placing = True
            self.paned.set_position(max(320, width - self._terminal_width))
            self._placing = False
        return False

    def _on_map(self, *_args) -> None:
        """Au premier affichage : replace le terminal puis accepte les réglages."""
        self._settled = False
        self._last_paned_width = -1
        GLib.timeout_add(200, self._place_paned)
        GLib.timeout_add(1400, self._settle)

    def _settle(self) -> bool:
        self._settled = True
        self._place_paned()
        return False

    def _on_paned_position(self, _paned, _param) -> None:
        if self._placing or not self._settled or not self._terminal_open:
            return
        width = self.paned.get_width()
        if width > 1:
            terminal = width - self.paned.get_position()
            if 240 <= terminal <= 1000:
                self._terminal_width = terminal

    def cancel_task(self) -> None:
        if not self.busy:
            return
        self.journal.emit(T("task.stop_requested"), "info")
        self.runner.cancel()

    def clear_terminal(self) -> None:
        self.journal.clear()
        self.terminal_pane.clear()

    def copy_terminal(self) -> None:
        text = self.journal.text()
        display = Gdk.Display.get_default()
        if display is not None:
            display.get_clipboard().set(text)
            self.toast(T("terminal.copied"))

    # ----------------------------------------------------------------- sections

    def _build_section_page(self, section_id: str) -> Adw.NavigationPage:
        from .pages import (  # import tardif : évite les cycles
            about,
            apps,
            catalog,
            changelog,
            downloads,
            files,
            home,
            install,
            settings,
            tweaks,
        )

        builders = {
            "home": home.build,
            "install": install.build,
            "apps": apps.build,
            "tweaks": tweaks.build,
            "catalog": catalog.build,
            "downloads": downloads.build,
            "files": files.build,
            "settings": settings.build,
            "about": about.build,
            "changelog": changelog.build,
        }
        builder = builders.get(section_id, home.build)
        return builder(self)

    def _select_section(self, section_id: str) -> None:
        self.active_section = section_id
        page = self._build_section_page(section_id)
        row = self.sidebar_rows.get(section_id)
        if row is not None:
            self.sidebar_list.select_row(row)
        self.nav.replace([page])

    def select_section(self, section_id: str) -> None:
        self._select_section(section_id)
        self.split.set_show_content(True)

    def refresh_current(self) -> None:
        """Reconstruit la page visible (ou rappelle son ``refresh_callback``)."""
        page = self.nav.get_visible_page()
        callback = getattr(page, "refresh_callback", None)
        if callback is not None:
            try:
                callback()
            except Exception as exc:  # noqa: BLE001
                self.journal.emit(str(exc), "err")
            return
        if self.nav.get_navigation_stack().get_n_items() > 1:
            self.pop_to_root()
        else:
            self._select_section(self.active_section)

    def refresh_section(self) -> None:
        """Reconstruit la section active si aucune page secondaire n'est ouverte."""
        if self.nav.get_navigation_stack().get_n_items() <= 1:
            self._select_section(self.active_section)

    def open_changelog(self) -> None:
        from .pages import changelog as changelog_page

        self.nav.push(changelog_page.build(self))
        self.split.set_show_content(True)

    def pop_to_root(self) -> None:
        while self.nav.get_navigation_stack().get_n_items() > 1:
            self.nav.pop()

    # ------------------------------------------------------------------- état

    def waydroid_state(self, refresh: bool = False) -> dict:
        """État Waydroid (paquet, service, session), mis en cache 4 secondes."""
        now = time.monotonic()
        stamp, cached = self._state_cache
        if not refresh and cached and now - stamp < 4.0:
            return cached
        state = waydroid.read_state(self.runner)
        self._state_cache = (now, state)
        return state

    def invalidate_state(self) -> None:
        self._state_cache = (0.0, {})

    # ---------------------------------------------------------- téléchargements

    def download_apk(
        self,
        url: str,
        name: str,
        *,
        source: str = "",
        version: str = "",
        size: int = 0,
        auto_install: bool = False,
    ) -> DownloadItem | None:
        """Lance un téléchargement dans le gestionnaire local."""
        if not url:
            self.toast(T("downloads.error_url"))
            return None
        callback = self._auto_install_download if auto_install else None
        item = self.downloads.add(
            url,
            name,
            source=source,
            version=version,
            size=size,
            auto_install=auto_install,
            callback=callback,
        )
        return item

    def _auto_install_download(self, item: DownloadItem) -> None:
        """Appelé depuis le thread de téléchargement : retour au thread GTK."""
        GLib.idle_add(self._install_downloaded, item)

    def _install_downloaded(self, item: DownloadItem) -> bool:
        if item.status != "done" or not Path(item.path).is_file():
            return False
        self.install_apk(Path(item.path))
        return False

    def _download_event_thread(self, event: str, item: DownloadItem) -> None:
        GLib.idle_add(self._download_event_ui, event, item)

    def _download_event_ui(self, event: str, item: DownloadItem) -> bool:
        if event == "start":
            self.journal.emit(T("downloads.log_start", name=item.name), "info")
        elif event == "done":
            self.journal.emit(
                T("downloads.log_done", name=item.name, size=format_size(item.size)), "ok"
            )
        elif event == "error":
            self.journal.emit(T("downloads.log_error", name=item.name, error=item.error), "err")
        elif event == "cancelled":
            self.journal.emit(T("downloads.log_cancelled", name=item.name), "info")
        for callback in list(self.download_ui_callbacks):
            try:
                callback(event, item)
            except Exception:  # noqa: BLE001
                pass
        self._update_download_bar()
        return False

    def _update_download_bar(self) -> None:
        """Barre globale : progression du téléchargement actif (hors commande)."""
        if self.busy:
            return
        active = self.downloads.active_item()
        if active is None:
            self.global_progress.set_visible(False)
            return
        self.global_progress.set_visible(True)
        self.global_bar.set_visible(True)
        self.global_label.set_visible(True)
        if active.status == "downloading":
            fraction = active.fraction
            self.global_bar.set_fraction(fraction)
            if active.size:
                label = T(
                    "downloads.ongoing_size",
                    name=active.name,
                    percent=int(fraction * 100),
                    received=format_size(active.received),
                    total=format_size(active.size),
                )
            else:
                label = T(
                    "downloads.ongoing",
                    name=active.name,
                    received=format_size(active.received),
                )
            self.global_label.set_label(label)
        else:
            self.global_bar.set_fraction(0.0)
            self.global_label.set_label(T("downloads.queued", name=active.name))

    def register_download_callback(self, callback: Callable[[str, DownloadItem], None]) -> None:
        self.download_ui_callbacks.append(callback)

    # ------------------------------------------------------------------ actions

    def _load_activity(self) -> list[dict[str, str]]:
        try:
            data = json.loads(paths.ACTIVITY_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        if not isinstance(data, list):
            return []
        return [entry for entry in data if isinstance(entry, dict) and entry.get("title")][-40:]

    def _save_activity(self) -> None:
        try:
            paths.ACTIVITY_FILE.parent.mkdir(parents=True, exist_ok=True)
            paths.ACTIVITY_FILE.write_text(
                json.dumps(self.activity[-40:], ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except OSError:
            pass

    def _record_activity(self, title: str) -> None:
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.activity.append({"time": stamp, "title": title})
        self.activity = self.activity[-40:]
        self._save_activity()

    def apply_density(self) -> None:
        """Densité compacte : moins d'espace autour des lignes."""
        compact = str(self.config.get("density") or "comfortable") == "compact"
        if compact:
            self.add_css_class("wda-compact")
        else:
            self.remove_css_class("wda-compact")

    def alert(self, title: str, body: str) -> None:
        """Boîte d'information simple (sans action destructive)."""
        try:
            dialog = Adw.AlertDialog(heading=title, body=body)
            dialog.add_response("ok", T("action.ok"))
            dialog.present(self)
        except AttributeError:  # libadwaita < 1.5
            self.toast(title)

    def toast(self, message: str, timeout: int = 4) -> None:
        if not message:
            return
        self.overlay.add_toast(Adw.Toast(title=message, timeout=timeout))

    def _begin_task(self, title: str) -> None:
        self.busy = True
        if not self._terminal_open:
            self.set_terminal_visible(True)
        self.spinner.set_visible(True)
        self.spinner.start()
        # Progression visible hors du terminal : barre + titre de la tâche.
        self.global_bar.set_fraction(0.0)
        self.global_label.set_label(title)
        self.global_bar.set_visible(True)
        self.global_label.set_visible(True)
        self.global_progress.set_visible(True)
        self.terminal_pane.begin(title)

    def set_global_fraction(self, fraction: float | None) -> None:
        """0..1 pour un téléchargement, ``None`` = barre indéterminée."""
        if fraction is None:
            self.global_bar.pulse()
            return
        self.global_bar.set_fraction(max(0.0, min(1.0, float(fraction))))

    def _pulse_global(self) -> bool:
        if not self.busy:
            return False
        self.global_bar.pulse()
        return True

    def _end_task(self, ok: bool) -> None:
        self.busy = False
        self.spinner.stop()
        self.spinner.set_visible(False)
        self.terminal_pane.end(ok)
        # Si un téléchargement tourne encore, sa barre reprend sa place.
        self.invalidate_state()
        GLib.timeout_add(60, self._restore_download_bar)

    def _restore_download_bar(self) -> bool:
        if not self.busy:
            self._update_download_bar()
            if self.downloads.active_item() is None:
                self.global_progress.set_visible(False)
        return False

    def exec(
        self,
        argv: list[str] | tuple[str, ...],
        root: bool = False,
        title: str | None = None,
        on_done: Callable[[Result], None] | None = None,
        success_message: str = "",
        record: bool = False,
    ) -> bool:
        """Lance une commande système en arrière-plan."""
        args = [str(item) for item in argv]
        if not args or not args[0]:
            return False
        if self.busy:
            self.toast(T("error.busy"))
            return False
        label = title or display_command(args, root)
        self._begin_task(label)

        def worker() -> None:
            result = self.runner.run(args, root=root)
            GLib.idle_add(self._finish_command, result, on_done, success_message, record, label)

        threading.Thread(target=worker, daemon=True).start()
        return True

    def exec_sequence(
        self,
        title: str,
        steps: list[tuple[list[str], bool]],
        on_done: Callable[[Result], None] | None = None,
        success_message: str = "",
        record: bool = False,
        continue_on_error: bool = False,
    ) -> bool:
        """Lance plusieurs commandes à la suite (arrêt à la première erreur)."""
        if not steps:
            return False
        if self.busy:
            self.toast(T("error.busy"))
            return False
        self._begin_task(title)

        def worker() -> None:
            last = Result(True, 0)
            for argv, root in steps:
                result = self.runner.run(argv, root=root)
                last = result
                if not result.ok and not continue_on_error:
                    break
            GLib.idle_add(self._finish_command, last, on_done, success_message, record, title)

        threading.Thread(target=worker, daemon=True).start()
        return True

    def _finish_command(
        self,
        result: Result,
        on_done,
        success_message: str,
        record: bool,
        label: str,
    ) -> bool:
        self._end_task(result.ok)
        if result.cancelled:
            self.toast(T("toast.cancelled"))
        elif result.ok:
            if record:
                self._record_activity(label)
            self.toast(success_message or T("toast.done"))
        else:
            self.toast(result.error or T("toast.failed", code=result.code))
        if on_done is not None:
            try:
                on_done(result)
            except Exception as exc:  # noqa: BLE001
                self.journal.emit(str(exc), "err")
        return False

    def run_job(
        self,
        title: str,
        worker: Callable,
        on_done: Callable[[bool, str], None] | None = None,
        success_message: str = "",
    ) -> bool:
        """Lance une tâche Python (téléchargement, recherche…) en arrière-plan.

        ``worker(runner, journal, report)`` renvoie ``(ok, message)`` ;
        ``report(fraction, texte)`` met à jour la barre de progression.
        """
        if self.busy:
            self.toast(T("error.busy"))
            return False
        self._begin_task(title)

        def report(fraction: float | None, text: str | None = None) -> None:
            GLib.idle_add(self.terminal_pane.set_fraction, fraction)
            GLib.idle_add(self.set_global_fraction, fraction)
            if text:
                self.journal.emit(text, "info")

        def thread() -> None:
            try:
                ok, message = worker(self.runner, self.journal, report)
            except Exception as exc:  # noqa: BLE001
                ok, message = False, str(exc)
            GLib.idle_add(self._finish_job, ok, message, on_done, success_message)

        threading.Thread(target=thread, daemon=True).start()
        return True

    def _finish_job(self, ok: bool, message: str, on_done, success_message: str) -> bool:
        self._end_task(ok)
        if ok:
            text = success_message or message
            if text:
                self.toast(text)
        else:
            if message:
                self.journal.emit(message, "err")
            self.toast(message or T("toast.failed", code=1))
        if on_done is not None:
            try:
                on_done(ok, message)
            except Exception as exc:  # noqa: BLE001
                self.journal.emit(str(exc), "err")
        return False

    # ------------------------------------------------------------------ Waydroid

    def install_apk(self, path: Path) -> bool:
        """Installe un APK dans Waydroid."""
        path = Path(path).expanduser()
        if not path.is_file():
            self.toast(T("error.apk_missing"))
            return False
        state = self.waydroid_state()
        if not state.get("installed"):
            self.toast(T("error.waydroid_missing"))
            return False
        name = path.name

        def done(result: Result) -> None:
            if result.ok:
                self.refresh_current()
            else:
                self.toast(T("apps.install_failed", name=name), timeout=6)

        return self.exec(
            waydroid.app_install(path),
            title=T("apps.installing", name=name),
            success_message=T("apps.installed", name=name),
            on_done=done,
            record=True,
        )

    # ----------------------------------------------------------------- fichiers

    def choose_file(self, title: str, callback: Callable[[Path], None], patterns: list[str] | None = None) -> None:
        """Ouvre un sélecteur de fichier (Gtk.FileDialog) puis appelle ``callback``."""
        try:
            dialog = Gtk.FileDialog(title=title, modal=True)
            if patterns:
                file_filter = Gtk.FileFilter(name=T("file.filter"))
                for pattern in patterns:
                    file_filter.add_pattern(pattern)
                filters = Gio.ListStore.new(Gtk.FileFilter)
                filters.append(file_filter)
                dialog.set_filters(filters)
                dialog.set_default_filter(file_filter)
            if paths.DOWNLOADS_DIR.is_dir():
                try:
                    dialog.set_initial_folder(Gio.File.new_for_path(str(paths.DOWNLOADS_DIR)))
                except (AttributeError, TypeError):
                    pass
        except (AttributeError, TypeError):
            self.toast(T("error.file_dialog"))
            return

        def on_done(dialog_ref, result) -> None:
            try:
                file = dialog_ref.open_finish(result)
            except GLib.Error:
                return
            if file is None:
                return
            path = file.get_path()
            if path:
                callback(Path(path))

        try:
            dialog.open(self, None, on_done)
        except (AttributeError, TypeError, GLib.Error):
            self.toast(T("error.file_dialog"))

    # ----------------------------------------------------------- réglages / MAJ

    def set_config(self, key: str, value) -> None:
        self.config[key] = value
        paths.save_config(self.config)
        if key in ("theme", "accent", "animations"):
            self.theme.apply(self.config)
        elif key == "density":
            self.apply_density()
        elif key == "terminal_open":
            self.set_terminal_visible(bool(value))

    def prompt_language(self) -> None:
        """Au premier lancement : propose le choix de la langue de l'application."""
        if self.config.get("language_chosen"):
            return
        # Popup bilingue français / anglais : la langue n'est pas encore choisie.
        dialog = Adw.AlertDialog(
            heading=i18n.TB("firstrun.title"), body=i18n.TB("firstrun.body", sep="\n")
        )
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_margin_top(6)

        def choose(code: str) -> None:
            dialog.close()
            self.config["language_chosen"] = True
            self.set_language(code)

        for code, name in i18n.available_languages().items():
            button = Gtk.Button(label=name, hexpand=True)
            if code == i18n.LANG:
                button.add_css_class("suggested-action")
            button.connect("clicked", lambda _button, c=code: choose(c))
            box.append(button)
        try:
            dialog.set_extra_child(box)
        except (AttributeError, TypeError):
            pass
        dialog.add_response("continue", i18n.TB("firstrun.continue"))
        dialog.set_default_response("continue")
        dialog.set_close_response("continue")

        def on_response(_dialog, response: str) -> None:
            if response == "continue":
                self.config["language_chosen"] = True
                paths.save_config(self.config)

        dialog.connect("response", on_response)
        dialog.present(self)

    def set_language(self, code: str) -> None:
        code = i18n.set_language(code)
        self.config["language"] = code
        paths.save_config(self.config)
        for section_id, row in self.sidebar_rows.items():
            key = getattr(row, "label_key", "")
            if key:
                row.set_title(T(key))
        self.terminal_pane.end(True)
        self.pop_to_root()
        self._select_section(self.active_section)

    def _check_updates_in_background(self) -> None:
        def worker() -> None:
            update = updater.check()
            GLib.idle_add(self._apply_update_state, update, True)

        threading.Thread(target=worker, daemon=True).start()

    def _apply_update_state(self, update, auto: bool = False) -> bool:
        self.app_update = update or updater.AppUpdate()
        self._sync_update_buttons()
        if (
            auto
            and self.app_update.available
            and bool(self.config.get("auto_update", True))
            and not self._auto_update_started
            and not self.busy
        ):
            # Mise à jour automatique demandée : on installe la nouvelle version
            # puis l'application se relance seule.
            self._auto_update_started = True
            self.toast(T("updater.auto_start", version=self.app_update.version))
            self.update_app()
            return False
        if not self.busy and self.nav.get_navigation_stack().get_n_items() <= 1:
            self.refresh_section()
        return False

    def check_app_update(self, auto: bool = False) -> None:
        """Vérifie la disponibilité d'une nouvelle version de l'application."""
        if self.busy:
            self.toast(T("error.busy"))
            return
        holder: dict[str, object] = {}

        def worker(runner, journal, report):
            update = updater.check()
            holder["update"] = update
            if update.available:
                return True, T("updater.available_msg", version=update.version)
            if update.error:
                return False, update.error
            return True, T("updater.uptodate_msg")

        def done(_ok: bool, _message: str) -> None:
            update = holder.get("update")
            if update is not None:
                self._apply_update_state(update, auto)

        self.run_job(T("updater.checking"), worker, on_done=done)

    def update_app(self) -> None:
        """Applique la mise à jour de l'application (release GitHub ou main)."""
        if self.busy:
            self.toast(T("error.busy"))
            return

        def worker(runner, journal, report):
            def on_log(text: str, tag: str = "out") -> None:
                journal.emit(text, tag)

            def progress(done: int, total: int | None) -> None:
                if total:
                    label = T(
                        "updater.download_progress_size",
                        done=done // 1024,
                        total=total // 1024,
                    )
                else:
                    label = T("updater.download_progress", done=done // 1024)
                report((done / total) if total else None, label)

            return updater.apply(on_log, progress)

        self.run_job(T("updater.updating"), worker, on_done=self._after_update)

    def _after_update(self, ok: bool, _message: str) -> None:
        """Après une mise à jour réussie : relance l'application automatiquement."""
        if not ok:
            self.refresh_current()
            return
        self._restart_app()

    def _restart_app(self) -> None:
        """Relance Waydroid Assistant avec les fichiers mis à jour, puis ferme."""
        launcher = paths.APP_DIR / paths.APP_SLUG
        commands: list[list[str]] = []
        if launcher.is_file():
            commands.append([str(launcher), "--no-update"])
            commands.append([sys.executable, str(launcher), "--no-update"])
        public = Path("/usr/local/bin") / paths.APP_SLUG
        if public.is_file():
            commands.append([str(public), "--no-update"])
        for command in commands:
            try:
                subprocess.Popen(
                    command,
                    start_new_session=True,
                    cwd=str(Path.home()),
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
                )
                break
            except OSError:
                continue
        GLib.timeout_add(500, self._quit)

    def _quit(self) -> bool:
        application = self.get_application()
        if application is not None:
            application.quit()
        return False

    def confirm_uninstall_self(self) -> None:
        from .pages import common

        def go() -> None:
            def done(ok: bool, _message: str) -> None:
                if ok:
                    self.close()
                else:
                    self.refresh_current()

            self.run_job(
                T("updater.uninstalling"),
                lambda runner, journal, report: updater.uninstall_self(
                    lambda line, tag="out": journal.emit(line, tag)
                ),
                on_done=done,
            )

        common.confirm(
            self,
            T("home.uninstall_title"),
            T("home.uninstall_body"),
            T("action.uninstall"),
            go,
        )

    def _on_window_close(self, *_args) -> bool:
        self.config["terminal_width"] = self._terminal_width
        paths.save_config(self.config)
        return False
