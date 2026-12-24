"""Réglages : apparence, langue, mises à jour et dossier de montage."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw  # noqa: E402

from .. import i18n, paths  # noqa: E402
from ..i18n import T  # noqa: E402
from ..theme import ACCENT_ORDER  # noqa: E402
from . import common  # noqa: E402

THEME_MODES = ("system", "light", "dark")
DENSITIES = ("comfortable", "compact")


def _index(codes: tuple[str, ...], value: str) -> int:
    return codes.index(value) if value in codes else 0


def build(window) -> Adw.NavigationPage:
    box = common.column()
    common.add(box, _appearance_group(window))
    common.add(box, _general_group(window))
    common.add(box, _updates_group(window))
    common.add(box, _folders_group(window))
    return common.page(window, T("section.settings"), common.scroller(box), refresh=window.refresh_section)


def _appearance_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("settings.appearance"), T("settings.appearance_sub"))

    theme_row = common.row(T("settings.theme"), T("settings.theme_sub"))
    theme_row.add_suffix(
        common.dropdown(
            [T(f"theme.{mode}") for mode in THEME_MODES],
            _index(THEME_MODES, str(window.config.get("theme") or "system")),
            lambda index: window.set_config("theme", THEME_MODES[index]),
        )
    )
    group.add(theme_row)

    accents = ("system", *ACCENT_ORDER)
    accent_row = common.row(T("settings.accent"), T("settings.accent_sub"))
    accent_row.add_suffix(
        common.dropdown(
            [T(f"accent.{name}") for name in accents],
            _index(accents, str(window.config.get("accent") or "system")),
            lambda index: window.set_config("accent", accents[index]),
        )
    )
    group.add(accent_row)

    animations_row = common.row(T("settings.animations"), T("settings.animations_sub"))
    animations_row.add_suffix(
        common.switch(
            bool(window.config.get("animations", True)),
            lambda active: window.set_config("animations", active),
        )
    )
    group.add(animations_row)

    density_row = common.row(T("settings.density"), T("settings.density_sub"))
    density_row.add_suffix(
        common.dropdown(
            [T(f"density.{name}") for name in DENSITIES],
            _index(DENSITIES, str(window.config.get("density") or "comfortable")),
            lambda index: window.set_config("density", DENSITIES[index]),
        )
    )
    group.add(density_row)
    return group


def _general_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("settings.general"), T("settings.general_sub"))

    languages = i18n.available_languages()
    codes = list(languages)
    current = str(window.config.get("language", "fr"))
    language_row = common.row(T("settings.language"), T("settings.language_sub"))
    language_row.add_suffix(
        common.dropdown(
            [languages[code] for code in codes],
            _index(tuple(codes), current),
            lambda index: window.set_language(codes[index]),
        )
    )
    group.add(language_row)

    terminal_row = common.row(T("settings.terminal"), T("settings.terminal_sub"))
    terminal_row.add_suffix(
        common.switch(
            bool(window.config.get("terminal_open", True)),
            lambda active: window.set_config("terminal_open", active),
        )
    )
    group.add(terminal_row)
    return group


def _updates_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("settings.updates"), T("settings.updates_sub"))

    check_row = common.row(T("settings.auto_check"), T("settings.auto_check_sub"))
    check_row.add_suffix(
        common.switch(
            bool(window.config.get("check_updates", True)),
            lambda active: window.set_config("check_updates", active),
        )
    )
    group.add(check_row)

    auto_row = common.row(T("settings.auto_update"), T("settings.auto_update_sub"))
    auto_row.add_suffix(
        common.switch(
            bool(window.config.get("auto_update", True)),
            lambda active: window.set_config("auto_update", active),
        )
    )
    group.add(auto_row)

    version_row = common.row(T("settings.installed_version"), f"v{paths.APP_VERSION}", "document-save-symbolic")
    version_row.add_suffix(common.text_button(T("action.check"), lambda: window.check_app_update()))
    version_row.add_suffix(
        common.text_button(T("action.update"), window.update_app, suggested=True)
    )
    group.add(version_row)
    return group


def _folders_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("settings.folders"), T("settings.folders_sub"))
    entry = common.entry(str(window.config.get("mount_dir") or paths.DEFAULT_MOUNT_DIR), width_chars=24)
    row = common.row(T("settings.mount_dir"), T("settings.mount_dir_sub"), "folder-symbolic")
    row.add_suffix(entry)

    def apply() -> None:
        text = entry.get_text().strip() or paths.DEFAULT_MOUNT_DIR
        window.set_config("mount_dir", text)
        window.toast(T("settings.mount_dir_saved"))

    row.add_suffix(common.text_button(T("action.apply"), apply, suggested=True))
    group.add(row)
    group.add(
        common.row(
            T("settings.downloads_dir"),
            str(paths.DOWNLOADS_DIR),
            "folder-download-symbolic",
            activatable=True,
            callback=lambda: common.open_folder(paths.DOWNLOADS_DIR),
        )
    )
    return group
