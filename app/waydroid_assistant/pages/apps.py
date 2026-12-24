"""Applications : installer un APK, lancer ou désinstaller les applications."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw  # noqa: E402

from .. import paths, waydroid  # noqa: E402
from ..i18n import T  # noqa: E402
from . import common  # noqa: E402


def build(window) -> Adw.NavigationPage:
    state = window.waydroid_state()
    installed = bool(state.get("installed"))
    box = common.column()

    if not installed:
        box.append(common.notice("dialog-warning-symbolic", T("install.not_installed_notice")))
    elif not waydroid.session_running(state):
        box.append(common.notice("dialog-information-symbolic", T("apps.session_notice")))

    # ------------------------------------------------------- installer un APK
    install_group = common.group(T("apps.install_group"), T("apps.install_desc"))
    choose_row = common.row(
        T("apps.choose_title"),
        T("apps.choose_sub"),
        "folder-open-symbolic",
    )
    choose_row.add_suffix(
        common.text_button(
            T("apps.choose_button"),
            lambda: window.choose_file(
                T("apps.choose_title"),
                lambda path: window.install_apk(path),
                ["*.apk", "*.APK"],
            ),
            suggested=True,
            icon="list-add-symbolic",
        )
    )
    install_group.add(choose_row)

    downloads_row = common.row(
        T("apps.downloads_title"),
        str(paths.DOWNLOADS_DIR),
        "folder-download-symbolic",
        activatable=True,
        callback=lambda: common.open_folder(paths.DOWNLOADS_DIR),
    )
    downloads_row.add_suffix(
        common.suffix_button(
            "go-next-symbolic",
            T("section.downloads"),
            lambda: window.select_section("downloads"),
        )
    )
    install_group.add(downloads_row)
    common.add(box, install_group)

    # ---------------------------------------------------- applications installées
    apps_group = common.group(T("apps.installed_group"), T("apps.installed_desc"))
    apps: list[dict[str, str]] = []
    list_ok = False
    if installed:
        list_ok, out = window.runner.capture(waydroid.app_list(), timeout=20)
        if list_ok:
            apps = waydroid.parse_app_list(out)

    if not installed:
        apps_group.add(common.row(T("apps.empty_title"), T("apps.empty_waydroid"), "application-x-addon-symbolic"))
    elif not list_ok:
        apps_group.add(common.row(T("apps.list_failed_title"), T("apps.list_failed_sub"), "dialog-warning-symbolic"))
    elif not apps:
        apps_group.add(common.row(T("apps.empty_title"), T("apps.empty_sub"), "application-x-addon-symbolic"))
    else:
        for app in apps:
            label = app["label"]
            package = app["package"]
            app_row = common.row(label, package)
            app_row.add_prefix(common.avatar(label, 34, small=True))
            app_row.add_suffix(
                common.suffix_button(
                    "media-playback-start-symbolic",
                    T("apps.launch"),
                    lambda package=package, label=label: window.exec(
                        waydroid.app_launch(package),
                        title=T("apps.launching", name=label),
                        success_message=T("apps.launched", name=label),
                    ),
                )
            )
            app_row.add_suffix(
                common.suffix_button(
                    "user-trash-symbolic",
                    T("apps.remove"),
                    lambda package=package, label=label: _ask_remove(window, package, label),
                    destructive=True,
                )
            )
            apps_group.add(app_row)
    common.add(box, apps_group)
    common.add(
        box,
        common.notice("dialog-information-symbolic", T("apps.help_notice")),
    )

    return common.page(window, T("section.apps"), common.scroller(box), refresh=window.refresh_section)


def _ask_remove(window, package: str, label: str) -> None:
    def go() -> None:
        window.exec(
            waydroid.app_remove(package),
            title=T("apps.removing", name=label),
            success_message=T("apps.removed", name=label),
            on_done=lambda _result: window.refresh_current(),
            record=True,
        )

    common.confirm(
        window,
        T("apps.remove_title", name=label),
        T("apps.remove_body", package=package, command=common.command_preview(waydroid.app_remove(package))),
        T("action.uninstall"),
        go,
    )
