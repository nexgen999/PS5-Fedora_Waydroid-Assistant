"""Correctifs et réglages Waydroid : réseau, fenêtres, affichage, propriétés."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk  # noqa: E402

from .. import waydroid  # noqa: E402
from ..i18n import T  # noqa: E402
from . import common  # noqa: E402


def build(window) -> Adw.NavigationPage:
    state = window.waydroid_state()
    installed = bool(state.get("installed"))
    box = common.column()
    if not installed:
        box.append(common.notice("dialog-warning-symbolic", T("install.not_installed_notice")))
    box.append(common.notice("dialog-information-symbolic", T("tweaks.session_note")))
    box.append(_network_group(window))
    box.append(_windows_group(window))
    box.append(_display_group(window, installed))
    box.append(_device_group(window))
    box.append(_apply_group(window))
    box.append(_gpu_group(window, installed))
    box.append(_bool_props_group(window))
    box.append(_text_props_group(window))
    box.append(_padding_group(window))
    return common.page(window, T("section.tweaks"), common.scroller(box), refresh=window.refresh_section)


# ---------------------------------------------------------------------- réseau


def _network_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("tweaks.network_group"), T("tweaks.network_desc"))

    forward_row = common.row(
        T("tweaks.network_title"),
        common.command_preview(waydroid.network_forward(), root=True),
        "network-server-symbolic",
    )
    forward_row.add_suffix(
        common.text_button(
            T("action.apply"),
            lambda: window.exec(
                waydroid.network_forward(),
                root=True,
                title=T("tweaks.network_title"),
                success_message=T("tweaks.network_done"),
                record=True,
            ),
            suggested=True,
        )
    )
    group.add(forward_row)

    check_row = common.row(
        T("tweaks.network_check_title"),
        common.command_preview(waydroid.network_forward_check(), root=True),
        "system-search-symbolic",
    )
    check_row.add_suffix(
        common.text_button(
            T("action.check"),
            lambda: window.exec(
                waydroid.network_forward_check(),
                root=True,
                title=T("tweaks.network_check_title"),
            ),
        )
    )
    group.add(check_row)

    ip_row = common.row(
        T("tweaks.ip_forward_title"),
        common.command_preview(waydroid.ip_forward_now(), root=True),
        "network-transmit-receive-symbolic",
    )
    ip_row.add_suffix(
        common.text_button(
            T("action.apply"),
            lambda: window.exec(
                waydroid.ip_forward_now(),
                root=True,
                title=T("tweaks.ip_forward_title"),
                success_message=T("tweaks.network_done"),
            ),
        )
    )
    group.add(ip_row)

    persist_row = common.row(
        T("tweaks.ip_forward_persist_title"),
        T("tweaks.ip_forward_persist_sub"),
        "document-save-symbolic",
    )

    def persist() -> None:
        def worker(runner, journal, report):
            result = runner.write(
                "/etc/sysctl.d/99-waydroid.conf", "net.ipv4.ip_forward = 1\n", root=True
            )
            if not result.ok:
                return False, result.error or T("toast.failed", code=result.code)
            result = runner.run(waydroid.ip_forward_reload(), root=True)
            if not result.ok:
                return False, result.error or T("toast.failed", code=result.code)
            return True, T("tweaks.network_done")

        window.run_job(
            T("tweaks.ip_forward_persist_title"),
            worker,
            on_done=lambda ok, _message: window._record_activity(T("tweaks.ip_forward_persist_title")) if ok else None,
        )

    persist_row.add_suffix(common.text_button(T("action.apply"), persist))
    group.add(persist_row)

    firewalld_row = common.row(
        T("tweaks.firewalld_title"),
        common.command_preview(waydroid.firewalld_trusted_script(), root=True),
        "network-firewall-symbolic",
    )
    firewalld_row.add_suffix(
        common.text_button(
            T("action.apply"),
            lambda: window.exec(
                waydroid.firewalld_trusted_script(),
                root=True,
                title=T("tweaks.firewalld_title"),
                success_message=T("tweaks.firewalld_done"),
                record=True,
            ),
        )
    )
    group.add(firewalld_row)

    notice_text = T("tweaks.network_notice")
    group.add(common.row(T("tweaks.network_note_title"), notice_text, "dialog-information-symbolic"))
    return group


# -------------------------------------------------------------------- fenêtres


def _windows_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("tweaks.windows_group"), T("tweaks.windows_desc"))
    row = common.row(
        T("tweaks.multi_title"),
        "$ waydroid prop set persist.waydroid.multi_windows true\n"
        "$ waydroid session stop\n"
        "$ sudo systemctl restart waydroid-container",
        "window-new-symbolic",
    )

    def multi(enable: bool) -> None:
        steps = [
            (waydroid.prop_set(waydroid.MULTI_WINDOWS, "true" if enable else "false"), False),
            *waydroid.restart_steps(),
        ]
        window.exec_sequence(
            T("tweaks.multi_enable") if enable else T("tweaks.multi_disable"),
            steps,
            success_message=T("tweaks.multi_done") if enable else T("tweaks.multi_reset_done"),
            on_done=lambda _result: window.refresh_current(),
            record=True,
        )

    row.add_suffix(
        common.text_button(
            T("tweaks.multi_enable"),
            lambda: multi(True),
            suggested=True,
            tooltip=T("tweaks.multi_enable_tip"),
        )
    )
    row.add_suffix(
        common.text_button(
            T("tweaks.reset"),
            lambda: multi(False),
            tooltip=T("tweaks.multi_reset_tip"),
        )
    )
    group.add(row)
    group.add(common.row(T("tweaks.multi_note_title"), T("tweaks.multi_note"), "dialog-information-symbolic"))
    return group


# ------------------------------------------------------------------- affichage


def _display_group(window, installed: bool) -> Adw.PreferencesGroup:
    group = common.group(T("tweaks.display_group"), T("tweaks.display_desc"))

    current = _current_resolution(window, installed)
    group.add(common.row(T("tweaks.current_resolution"), current, "video-display-symbolic"))

    # ----- résolution
    res_row = common.row(T("tweaks.resolution_title"), T("tweaks.resolution_sub"))
    width_entry = common.entry("1920", width_chars=5)
    height_entry = common.entry("1080", width_chars=5)
    presets = list(waydroid.RESOLUTION_PRESETS)

    def on_preset(index: int) -> None:
        if index < len(presets):
            width, height = presets[index]
            width_entry.set_text(str(width))
            height_entry.set_text(str(height))

    labels = [f"{width} × {height}" for width, height in presets] + [T("tweaks.custom")]
    res_row.add_suffix(common.dropdown(labels, 0, on_preset))
    res_row.add_suffix(width_entry)
    res_row.add_suffix(Gtk.Label(label="×", valign=Gtk.Align.CENTER, css_classes=["dim-label"]))
    res_row.add_suffix(height_entry)

    def apply_resolution() -> None:
        try:
            width = int(width_entry.get_text().strip())
            height = int(height_entry.get_text().strip())
        except ValueError:
            window.toast(T("tweaks.invalid_number"))
            return
        if not (200 <= width <= 9999 and 200 <= height <= 9999):
            window.toast(T("tweaks.invalid_resolution"))
            return
        steps = [
            (waydroid.prop_set(waydroid.WIDTH, str(width)), False),
            (waydroid.prop_set(waydroid.HEIGHT, str(height)), False),
            (waydroid.prop_set(waydroid.WIDTH_PADDING, "0"), False),
            (waydroid.prop_set(waydroid.HEIGHT_PADDING, "0"), False),
            *waydroid.restart_steps(),
        ]
        window.exec_sequence(
            T("tweaks.resolution_apply"),
            steps,
            success_message=T("tweaks.resolution_done", width=width, height=height),
            on_done=lambda _result: window.refresh_current(),
            record=True,
        )

    res_row.add_suffix(
        common.suffix_button(
            "object-select-symbolic",
            T("tweaks.resolution_apply"),
            apply_resolution,
            suggested=True,
        )
    )
    group.add(res_row)

    # ----- DPI
    dpi_row = common.row(T("tweaks.dpi_title"), T("tweaks.dpi_sub"))
    dpi_presets = list(waydroid.DPI_PRESETS)
    default_dpi = waydroid.DEFAULT_DPI
    dpi_entry = common.entry(str(default_dpi), width_chars=5)

    def on_dpi_preset(index: int) -> None:
        if index < len(dpi_presets):
            dpi_entry.set_text(str(dpi_presets[index]))

    dpi_labels = [str(value) for value in dpi_presets] + [T("tweaks.custom")]
    dpi_row.add_suffix(common.dropdown(dpi_labels, dpi_presets.index(default_dpi), on_dpi_preset))
    dpi_row.add_suffix(dpi_entry)

    def apply_dpi() -> None:
        try:
            dpi = int(dpi_entry.get_text().strip())
        except ValueError:
            window.toast(T("tweaks.invalid_number"))
            return
        if not (72 <= dpi <= 640):
            window.toast(T("tweaks.invalid_dpi"))
            return
        window.exec(
            waydroid.wm_density(dpi),
            root=True,
            title=T("tweaks.dpi_apply"),
            success_message=T("tweaks.dpi_done", dpi=dpi),
            record=True,
        )

    dpi_row.add_suffix(
        common.suffix_button(
            "object-select-symbolic",
            T("tweaks.dpi_apply"),
            apply_dpi,
            suggested=True,
        )
    )
    dpi_row.add_suffix(
        common.suffix_button(
            "edit-undo-symbolic",
            T("tweaks.dpi_reset"),
            lambda: window.exec(
                waydroid.wm_density_reset(),
                root=True,
                title=T("tweaks.dpi_reset"),
                success_message=T("tweaks.dpi_reset_done"),
            ),
        )
    )
    group.add(dpi_row)

    # ----- remise à zéro
    reset_row = common.row(
        T("tweaks.display_reset_title"),
        "$ sudo waydroid shell -- wm size reset\n"
        "$ sudo waydroid shell -- wm density reset\n"
        '$ waydroid prop set persist.waydroid.width ""\n'
        '$ waydroid prop set persist.waydroid.height ""\n'
        "$ waydroid session stop\n"
        "$ sudo systemctl restart waydroid-container",
        "edit-undo-symbolic",
    )

    def ask_reset() -> None:
        def go() -> None:
            steps = [
                (waydroid.wm_size_reset(), True),
                (waydroid.wm_density_reset(), True),
                (waydroid.prop_unset(waydroid.WIDTH), False),
                (waydroid.prop_unset(waydroid.HEIGHT), False),
                (waydroid.prop_unset(waydroid.WIDTH_PADDING), False),
                (waydroid.prop_unset(waydroid.HEIGHT_PADDING), False),
                *waydroid.restart_steps(),
            ]
            window.exec_sequence(
                T("tweaks.display_reset_title"),
                steps,
                success_message=T("tweaks.display_reset_done"),
                on_done=lambda _result: window.refresh_current(),
                record=True,
                continue_on_error=True,
            )

        common.confirm(
            window,
            T("tweaks.display_reset_confirm_title"),
            T("tweaks.display_reset_confirm_body"),
            T("action.reset"),
            go,
            destructive=False,
        )

    reset_row.add_suffix(common.text_button(T("tweaks.reset"), ask_reset))
    group.add(reset_row)
    group.add(common.row(T("tweaks.display_note_title"), T("tweaks.display_note"), "dialog-information-symbolic"))
    return group


# ------------------------------------------------------- tablette / téléphone


def _device_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("tweaks.device_group"), T("tweaks.device_desc"))
    for mode in ("tablet", "phone"):
        width, height, dpi = waydroid.DEVICE_MODES[mode]
        row = common.row(
            T(f"tweaks.{mode}_title"),
            T(f"tweaks.{mode}_sub", width=width, height=height, dpi=dpi),
            "video-display-symbolic",
        )
        row.add_suffix(
            common.text_button(
                T("action.apply"),
                lambda mode=mode: window.exec_sequence(
                    T(f"tweaks.{mode}_title"),
                    waydroid.device_mode_steps(mode),
                    success_message=T(f"tweaks.{mode}_done"),
                    on_done=lambda _result: window.refresh_current(),
                    record=True,
                    continue_on_error=True,
                ),
                suggested=(mode == "tablet"),
            )
        )
        group.add(row)

    rotation_row = common.row(
        T("tweaks.rotation_title"),
        "$ sudo waydroid shell -- settings put system accelerometer_rotation 0\n"
        "$ sudo waydroid shell -- settings put system accelerometer_rotation 1",
        "object-rotate-left-symbolic",
    )

    def rotation(allow: bool) -> None:
        window.exec_sequence(
            T("tweaks.rotation_allow") if allow else T("tweaks.rotation_block"),
            waydroid.rotation_lock_steps(allow),
            success_message=T("tweaks.rotation_allowed") if allow else T("tweaks.rotation_blocked"),
            on_done=lambda _result: window.refresh_current(),
            record=True,
            continue_on_error=True,
        )

    rotation_row.add_suffix(
        common.text_button(T("tweaks.rotation_block"), lambda: rotation(False), suggested=True)
    )
    rotation_row.add_suffix(common.text_button(T("tweaks.rotation_allow"), lambda: rotation(True)))
    group.add(rotation_row)
    group.add(common.row(T("tweaks.device_note_title"), T("tweaks.device_note"), "dialog-information-symbolic"))
    return group


# --------------------------------------------------------- appliquer les props


def _apply_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("tweaks.apply_group"), T("tweaks.apply_desc"))
    row = common.row(
        T("tweaks.apply_title"),
        "$ waydroid session stop\n$ sudo systemctl restart waydroid-container",
        "view-refresh-symbolic",
    )
    row.add_suffix(
        common.text_button(
            T("action.apply"),
            lambda: window.exec_sequence(
                T("tweaks.apply_title"),
                waydroid.restart_steps(),
                success_message=T("tweaks.apply_done"),
                on_done=lambda _result: window.refresh_current(),
                record=True,
            ),
            suggested=True,
        )
    )
    group.add(row)
    return group


# ------------------------------------------------------------------------- GPU


def _gpu_group(window, installed: bool) -> Adw.PreferencesGroup:
    group = common.group(T("tweaks.gpu_group"), T("tweaks.gpu_desc"))
    group.add(common.row(T("tweaks.gpu_note_title"), T("tweaks.gpu_note"), "dialog-information-symbolic"))

    software_row = common.row(
        T("tweaks.gpu_software_title"),
        T("tweaks.gpu_software_sub"),
        "video-display-symbolic",
    )
    software_row.add_suffix(
        common.text_button(
            T("action.apply"),
            lambda: _apply_gpu_mode(window, True),
            suggested=True,
        )
    )
    group.add(software_row)

    restore_row = common.row(
        T("tweaks.gpu_restore_title"),
        T("tweaks.gpu_restore_sub"),
        "video-display-symbolic",
    )
    restore_row.add_suffix(
        common.text_button(T("action.apply"), lambda: _apply_gpu_mode(window, False))
    )
    group.add(restore_row)
    return group


def _apply_gpu_mode(window, software: bool) -> None:
    title = T("tweaks.gpu_software_title") if software else T("tweaks.gpu_restore_title")
    success = T("tweaks.gpu_done") if software else T("tweaks.gpu_restored")

    def worker(runner, journal, report):
        ok, out = runner.capture(["cat", str(waydroid.CFG_PATH)], root=True, timeout=30)
        if not ok:
            return False, T("tweaks.gpu_cfg_missing")
        patched = waydroid.patch_waydroid_cfg(out, software)
        if patched != out:
            result = runner.write(waydroid.CFG_PATH, patched, root=True)
            if not result.ok:
                return False, result.error or T("toast.failed", code=result.code)
        result = runner.run(waydroid.upgrade_images(props_only=True), root=True)
        if not result.ok:
            return False, result.error or T("toast.failed", code=result.code)
        return True, success

    window.run_job(
        title,
        worker,
        on_done=lambda ok, _message: window._record_activity(title) if ok else None,
        success_message=success,
    )


def _current_resolution(window, installed: bool) -> str:
    if not installed:
        return "—"
    values = []
    for prop_name in (waydroid.WIDTH, waydroid.HEIGHT):
        ok, out = window.runner.capture(waydroid.prop_get(prop_name), timeout=8)
        value = waydroid.parse_prop_get(out) if ok else ""
        values.append(value)
    width, height = values
    if width.isdigit() and height.isdigit():
        return f"{width} × {height}"
    return T("tweaks.current_resolution_default")


# ------------------------------------------------------------ propriétés bool


def _read_prop(window, prop: waydroid.Prop) -> str:
    if not window.waydroid_state().get("installed"):
        return prop.default
    ok, out = window.runner.capture(waydroid.prop_get(prop.name), timeout=8)
    if not ok:
        return prop.default
    value = waydroid.parse_prop_get(out)
    return value if value != "" else prop.default


def _bool_props_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("tweaks.behaviour_group"), T("tweaks.behaviour_desc"))
    for prop in waydroid.BOOL_PROPS:
        value = waydroid.parse_bool(_read_prop(window, prop), waydroid.parse_bool(prop.default))

        def on_toggle(active: bool, prop: waydroid.Prop = prop) -> None:
            window.exec(
                waydroid.prop_set(prop.name, "true" if active else "false"),
                title=T(prop.title_key),
                success_message=T("tweaks.prop_applied", prop=prop.short),
            )

        row = common.row(T(prop.title_key), f"{T(prop.desc_key)}  ·  {prop.name}", "emblem-system-symbolic")
        row.add_suffix(
            common.suffix_button(
                "edit-undo-symbolic",
                T("tweaks.reset"),
                lambda prop=prop: window.exec(
                    waydroid.prop_set(prop.name, prop.default),
                    title=T("tweaks.reset"),
                    success_message=T("tweaks.prop_applied", prop=prop.short),
                ),
            )
        )
        row.add_suffix(common.switch(value, on_toggle))
        group.add(row)
    return group


# ------------------------------------------------------- propriétés texte (apps)


def _text_props_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("tweaks.apps_group"), T("tweaks.apps_desc"))
    for prop in waydroid.STRING_PROPS:
        current = _read_prop(window, prop) if prop.default == "" else prop.default
        entry = common.entry(current, placeholder="com.rovio.*", width_chars=22)
        row = common.row(T(prop.title_key), f"{T(prop.desc_key)}  ·  {prop.name}", "application-x-addon-symbolic")
        row.add_suffix(entry)

        def apply(prop: waydroid.Prop = prop, entry: Gtk.Entry = entry) -> None:
            text = entry.get_text().strip()
            if len(text) > 91:
                window.toast(T("tweaks.too_long"))
                return
            window.exec(
                waydroid.prop_set(prop.name, text),
                title=T(prop.title_key),
                success_message=T("tweaks.prop_applied", prop=prop.short),
            )

        def clear(prop: waydroid.Prop = prop, entry: Gtk.Entry = entry) -> None:
            entry.set_text("")
            window.exec(
                waydroid.prop_unset(prop.name),
                title=T(prop.title_key),
                success_message=T("tweaks.prop_cleared", prop=prop.short),
            )

        row.add_suffix(
            common.text_button(T("action.apply"), apply, suggested=True)
        )
        row.add_suffix(common.suffix_button("user-trash-symbolic", T("action.clear"), clear))
        wda_prop_finalize(entry, apply, window)
        group.add(row)
    return group


def wda_prop_finalize(entry: Gtk.Entry, apply, window) -> None:
    """La touche Entrée applique la valeur saisie."""
    try:
        entry.connect("activate", lambda *_: apply())
    except (AttributeError, TypeError):
        pass


# --------------------------------------------------------------------- marges


def _padding_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("tweaks.padding_group"), T("tweaks.padding_desc"))
    for prop in waydroid.INT_PROPS:
        current = _read_prop(window, prop)
        entry = common.entry(current if current.isdigit() else prop.default, width_chars=6)
        row = common.row(T(prop.title_key), f"{T(prop.desc_key)}  ·  {prop.name}", "video-display-symbolic")
        row.add_suffix(entry)

        def apply(prop: waydroid.Prop = prop, entry: Gtk.Entry = entry) -> None:
            text = entry.get_text().strip()
            if not text.isdigit() or not (0 <= int(text) <= 9999):
                window.toast(T("tweaks.invalid_number"))
                return
            window.exec(
                waydroid.prop_set(prop.name, text),
                title=T(prop.title_key),
                success_message=T("tweaks.prop_applied", prop=prop.short),
            )

        def reset(prop: waydroid.Prop = prop, entry: Gtk.Entry = entry) -> None:
            entry.set_text(prop.default)
            window.exec(
                waydroid.prop_set(prop.name, prop.default),
                title=T("tweaks.reset"),
                success_message=T("tweaks.prop_applied", prop=prop.short),
            )

        row.add_suffix(common.text_button(T("action.apply"), apply, suggested=True))
        row.add_suffix(common.suffix_button("edit-undo-symbolic", T("tweaks.reset"), reset))
        group.add(row)
    return group
