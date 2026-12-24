"""Waydroid : installer, désinstaller, service, conteneur, image, diagnostics."""

from __future__ import annotations

from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw  # noqa: E402

from .. import i18n, waydroid  # noqa: E402
from ..i18n import T  # noqa: E402
from . import common  # noqa: E402


def build(window) -> Adw.NavigationPage:
    state = window.waydroid_state(refresh=True)
    installed = bool(state.get("installed"))
    box = common.column()

    if not installed:
        box.append(common.notice("dialog-warning-symbolic", T("install.not_installed_notice")))

    common.add(box, _package_group(window, state, installed))
    common.add(box, _service_group(window, state))
    common.add(box, _container_group(window))
    common.add(box, _image_group(window, state, installed))
    common.add(box, _launch_group(window))
    common.add(box, _gapps_group(window, installed))
    common.add(box, _diagnostics_group(window))

    return common.page(window, T("section.install"), common.scroller(box), refresh=window.refresh_section)


# ---------------------------------------------------------------------- paquet


def _package_group(window, state: dict, installed: bool) -> Adw.PreferencesGroup:
    pkg_group = common.group(T("install.pkg_group"), T("install.pkg_desc"))

    install_row = common.row(
        T("install.install_title"),
        common.command_preview(waydroid.install_pkg(), root=True),
        "system-software-install-symbolic",
    )
    install_row.add_suffix(
        common.text_button(
            T("action.install"),
            lambda: window.exec(
                waydroid.install_pkg(),
                root=True,
                title=T("install.install_title"),
                success_message=T("install.installed_toast"),
                on_done=lambda _result: window.refresh_current(),
                record=True,
            ),
            suggested=True,
            icon="folder-download-symbolic",
        )
    )
    if installed:
        install_row.set_subtitle(T("install.installed_version", version=str(state.get("package_version") or "")))
        install_row.add_suffix(common.pill(T("state.installed"), "ok"))
    pkg_group.add(install_row)

    remove_row = common.row(
        T("install.remove_title"),
        common.command_preview(waydroid.remove_pkg(), root=True),
        "user-trash-symbolic",
    )

    def ask_remove() -> None:
        common.confirm(
            window,
            T("install.remove_confirm_title"),
            T("install.remove_confirm_body", command=common.command_preview(waydroid.remove_pkg(), root=True)),
            T("action.uninstall"),
            lambda: window.exec(
                waydroid.remove_pkg(),
                root=True,
                title=T("install.remove_title"),
                success_message=T("install.removed_toast"),
                on_done=lambda _result: window.refresh_current(),
                record=True,
            ),
        )

    remove_row.add_suffix(common.text_button(T("action.uninstall"), ask_remove, destructive=True))
    pkg_group.add(remove_row)
    return pkg_group


# --------------------------------------------------------------------- service


def _service_group(window, state: dict) -> Adw.PreferencesGroup:
    service_group = common.group(T("install.service_group"), T("install.service_desc"))
    active = str(state.get("service") or "").lower() == "active"
    service_row = common.row(
        T("install.service_title"),
        T("install.service_state", state=str(state.get("service") or "inactive")),
        "media-playback-start-symbolic",
    )
    service_row.add_suffix(
        common.pill(T("state.active") if active else T("state.inactive"), "ok" if active else "muted")
    )
    for action, icon, label_key in (
        ("start", "media-playback-start-symbolic", "install.service_start"),
        ("stop", "media-playback-stop-symbolic", "install.service_stop"),
        ("restart", "view-refresh-symbolic", "install.service_restart"),
    ):
        service_row.add_suffix(
            common.suffix_button(
                icon,
                T(label_key),
                lambda action=action, label_key=label_key: window.exec(
                    waydroid.service(action),
                    root=True,
                    title=T(label_key),
                    success_message=T("install.service_done", action=T(label_key)),
                    on_done=lambda _result: window.refresh_current(),
                ),
                suggested=(action == "start" and not active),
            )
        )
    service_group.add(service_row)
    return service_group


# ------------------------------------------------------------------- conteneur


def _container_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("install.container_group"), T("install.container_desc"))
    row = common.row(
        T("install.container_title"),
        "$ sudo waydroid container start|stop|restart|freeze|unfreeze",
        "system-run-symbolic",
    )
    for action, icon, label_key in (
        ("start", "media-playback-start-symbolic", "install.container_start"),
        ("stop", "media-playback-stop-symbolic", "install.container_stop"),
        ("restart", "view-refresh-symbolic", "install.container_restart"),
        ("freeze", "media-playback-pause-symbolic", "install.container_freeze"),
        ("unfreeze", "media-playback-start-symbolic", "install.container_unfreeze"),
    ):
        row.add_suffix(
            common.suffix_button(
                icon,
                T(label_key),
                lambda action=action, label_key=label_key: window.exec(
                    waydroid.container_action(action),
                    root=True,
                    title=T(label_key),
                    success_message=T("install.container_done", action=T(label_key)),
                    on_done=lambda _result: window.refresh_current(),
                ),
            )
        )
    group.add(row)
    group.add(common.row(T("install.container_note_title"), T("install.container_note"), "dialog-information-symbolic"))
    return group


# ----------------------------------------------------------------- image Android


def _image_group(window, state: dict, installed: bool) -> Adw.PreferencesGroup:
    image_group = common.group(T("install.image_group"), T("install.image_desc"))
    image_group.add(
        common.row(T("install.image_type"), T("install.image_type_sub"), "drive-harddisk-symbolic")
    )

    selected = {"type": "VANILLA", "rom": "lineage"}

    def init_command() -> str:
        return common.command_preview(
            waydroid.init_image(selected["type"], rom_type=selected["rom"]), root=True
        )

    init_row = common.row(
        T("install.init_title"),
        T("install.init_cmd", command=init_command()),
        "folder-download-symbolic",
    )

    def on_type(index: int) -> None:
        selected["type"] = waydroid.SYSTEM_TYPES[index] if 0 <= index < len(waydroid.SYSTEM_TYPES) else "VANILLA"
        init_row.set_subtitle(T("install.init_cmd", command=init_command()))

    type_row = common.row(T("install.image_choice"), T("install.image_choice_sub"), "folder-download-symbolic")
    type_row.add_suffix(
        common.dropdown(
            list(waydroid.SYSTEM_TYPES),
            waydroid.SYSTEM_TYPES.index(selected["type"]),
            on_type,
        )
    )
    image_group.add(type_row)

    rom_labels = [T(f"install.rom.{rom}") for rom in waydroid.ROM_TYPES]

    def on_rom(index: int) -> None:
        selected["rom"] = waydroid.ROM_TYPES[index] if 0 <= index < len(waydroid.ROM_TYPES) else "lineage"
        init_row.set_subtitle(T("install.init_cmd", command=init_command()))

    rom_row = common.row(T("install.rom_choice"), T("install.rom_choice_sub"), "drive-harddisk-symbolic")
    rom_row.add_suffix(
        common.dropdown(rom_labels, waydroid.ROM_TYPES.index(selected["rom"]), on_rom)
    )
    image_group.add(rom_row)

    init_row.add_suffix(
        common.text_button(
            T("action.initialize"),
            lambda: window.exec(
                waydroid.init_image(selected["type"], rom_type=selected["rom"]),
                root=True,
                title=T("install.init_title"),
                success_message=T("install.init_done"),
                on_done=lambda _result: window.refresh_current(),
                record=True,
            ),
            suggested=installed and not state.get("layer"),
        )
    )
    image_group.add(init_row)

    upgrade_row = common.row(
        T("install.upgrade_title"),
        common.command_preview(waydroid.upgrade_images(), root=True),
        "view-refresh-symbolic",
    )
    upgrade_row.add_suffix(
        common.text_button(
            T("action.update"),
            lambda: window.exec(
                waydroid.upgrade_images(),
                root=True,
                title=T("install.upgrade_title"),
                success_message=T("install.upgrade_done"),
                on_done=lambda _result: window.refresh_current(),
            ),
        )
    )
    image_group.add(upgrade_row)

    reset_row = common.row(T("install.reset_title"), T("install.reset_sub"), "user-trash-symbolic")

    def ask_reset() -> None:
        common.confirm(
            window,
            T("install.reset_confirm_title"),
            T("install.reset_confirm_body", type=selected["type"]),
            T("install.reset_title"),
            lambda: window.exec(
                waydroid.reset_script(Path.home(), selected["type"], selected["rom"]),
                root=True,
                title=T("install.reset_title"),
                success_message=T("install.reset_done"),
                on_done=lambda _result: window.refresh_current(),
                record=True,
            ),
        )

    reset_row.add_suffix(common.text_button(T("action.reset"), ask_reset, destructive=True))
    image_group.add(reset_row)
    return image_group


# ----------------------------------------------------------------------- lancer


def _launch_group(window) -> Adw.PreferencesGroup:
    launch_group = common.group(T("install.launch_group"), T("install.launch_desc"))
    session_start_row = common.row(
        T("install.session_start_title"),
        T("install.session_start_sub", command=common.command_preview(waydroid.session_start())),
        "media-playback-start-symbolic",
    )
    session_start_row.add_suffix(
        common.text_button(
            T("install.session_start_button"),
            lambda: window.exec(
                waydroid.session_start(),
                title=T("install.session_start_title"),
                success_message=T("install.session_start_done"),
                on_done=lambda _result: window.refresh_current(),
            ),
            icon="media-playback-start-symbolic",
            tooltip=T("install.session_start_note"),
        )
    )
    launch_group.add(session_start_row)
    ui_row = common.row(
        T("install.show_ui_title"),
        common.command_preview(waydroid.show_ui()),
        "media-playback-start-symbolic",
    )
    ui_row.add_suffix(
        common.text_button(
            T("action.launch"),
            lambda: window.exec(
                waydroid.show_ui(),
                title=T("install.show_ui_title"),
                success_message=T("install.show_ui_done"),
            ),
            suggested=True,
        )
    )
    launch_group.add(ui_row)

    session_row = common.row(
        T("install.session_stop_title"),
        common.command_preview(waydroid.session_stop()),
        "media-playback-stop-symbolic",
    )
    session_row.add_suffix(
        common.text_button(
            T("action.stop"),
            lambda: window.exec(
                waydroid.session_stop(),
                title=T("install.session_stop_title"),
                success_message=T("install.session_stop_done"),
                on_done=lambda _result: window.refresh_current(),
            ),
        )
    )
    launch_group.add(session_row)
    return launch_group


# --------------------------------------------------------------- Google Play (GAPPS)


def _gapps_group(window, installed: bool) -> Adw.PreferencesGroup:
    group = common.group(T("install.gapps_group"), T("install.gapps_desc"))
    group.add(common.row(T("install.gapps_notice_title"), T("install.gapps_notice"), "dialog-information-symbolic"))

    id_row = common.row(
        T("install.gapps_id_title"),
        common.command_preview(waydroid.android_id_script(), root=True),
        "network-server-symbolic",
    )
    id_row.add_suffix(
        common.text_button(
            T("install.gapps_id_button"),
            lambda: window.exec(
                waydroid.android_id_script(),
                root=True,
                title=T("install.gapps_id_title"),
                success_message=T("install.gapps_id_done"),
            ),
            icon="system-search-symbolic",
            suggested=installed,
        )
    )
    group.add(id_row)

    register_row = common.row(
        T("install.gapps_register_title"),
        "https://www.google.com/android/uncertified",
        "web-browser-symbolic",
        activatable=True,
        callback=lambda: common.open_url("https://www.google.com/android/uncertified"),
    )
    group.add(register_row)
    group.add(
        common.row(
            T("install.gapps_restart_title"),
            common.command_preview(waydroid.session_stop()),
            "media-playback-stop-symbolic",
        )
    )
    return group


# ------------------------------------------------------------------ diagnostics


def _diagnostics_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("install.diag_group"), T("install.diag_desc"))

    log_row = common.row(
        T("install.diag_log_title"),
        common.command_preview(waydroid.log_follow()),
        "utilities-terminal-symbolic",
    )
    log_row.add_suffix(
        common.text_button(
            T("install.diag_show"),
            lambda: window.exec(
                waydroid.log_follow(),
                title=T("install.diag_log_title"),
                success_message=T("install.diag_log_done"),
            ),
            icon="utilities-terminal-symbolic",
        )
    )
    log_row.add_suffix(
        common.suffix_button(
            "user-trash-symbolic",
            T("install.diag_log_clear"),
            lambda: window.exec(
                waydroid.log_clear(),
                title=T("install.diag_log_clear"),
                success_message=T("install.diag_log_cleared"),
            ),
        )
    )
    group.add(log_row)

    logcat_row = common.row(
        T("install.diag_logcat_title"),
        common.command_preview(waydroid.logcat(), root=True),
        "utilities-terminal-symbolic",
    )
    logcat_row.add_suffix(
        common.text_button(
            T("install.diag_show"),
            lambda: window.exec(
                waydroid.logcat(),
                root=True,
                title=T("install.diag_logcat_title"),
                success_message=T("install.diag_logcat_done"),
            ),
        )
    )
    group.add(logcat_row)

    status_row = common.row(
        T("install.diag_status_title"),
        common.command_preview(waydroid.service_status()),
        "emblem-system-symbolic",
    )
    status_row.add_suffix(
        common.text_button(
            T("install.diag_show"),
            lambda: window.exec(
                waydroid.service_status(),
                title=T("install.diag_status_title"),
                success_message=T("toast.done"),
            ),
        )
    )
    group.add(status_row)

    kernel_row = common.row(
        T("install.diag_kernel_title"),
        common.command_preview(waydroid.kernel_check()),
        "application-x-firmware-symbolic",
    )
    kernel_row.add_suffix(
        common.text_button(
            T("action.check"),
            lambda: window.exec(
                waydroid.kernel_check(),
                title=T("install.diag_kernel_title"),
                success_message=T("install.diag_kernel_done"),
            ),
        )
    )
    group.add(kernel_row)

    network_row = common.row(
        T("install.diag_network_title"),
        common.command_preview(waydroid.network_info()),
        "network-server-symbolic",
    )
    network_row.add_suffix(
        common.text_button(
            T("install.diag_show"),
            lambda: window.exec(
                waydroid.network_info(),
                title=T("install.diag_network_title"),
                success_message=T("toast.done"),
            ),
        )
    )
    group.add(network_row)

    group.add(
        common.row(
            T("install.diag_bug_title"),
            T("install.diag_bug_sub"),
            "web-browser-symbolic",
            activatable=True,
            callback=lambda: common.open_url("https://github.com/waydroid/waydroid/issues/new/choose"),
        )
    )
    # Référence à i18n pour garder le module cohérent avec les autres pages.
    _ = i18n.LANG
    return group
