"""Page « À propos » : version, licence, liens et maintenance de l'application."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk  # noqa: E402

from .. import catalog, paths  # noqa: E402
from ..i18n import T  # noqa: E402
from . import common  # noqa: E402


def build(window) -> Adw.NavigationPage:
    box = common.column()

    hero = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, halign=Gtk.Align.CENTER)
    hero.set_margin_top(24)
    hero.set_margin_bottom(12)
    icon_file = paths.ICONS_DIR / "256" / f"{paths.APP_SLUG}.png"
    if not icon_file.is_file():
        icon_file = paths.ICONS_DIR / "128" / f"{paths.APP_SLUG}.png"
    if not icon_file.is_file():
        icon_file = paths.ICONS_DIR / f"{paths.APP_SLUG}.png"
    if icon_file.is_file():
        image = Gtk.Image.new_from_file(str(icon_file))
        image.set_pixel_size(112)
        image.set_halign(Gtk.Align.CENTER)
        hero.append(image)
    name = Gtk.Label(label=paths.APP_NAME, use_markup=False)
    name.add_css_class("title-1")
    hero.append(name)
    version = Gtk.Label(label=T("about.version", version=paths.APP_VERSION), use_markup=False)
    version.add_css_class("dim-label")
    hero.append(version)
    common.add(box, hero)

    links = common.group(T("about.links"))
    links.add(
        common.row(
            T("about.repo"),
            paths.REPO_URL,
            "web-browser-symbolic",
            activatable=True,
            callback=lambda: common.open_url(paths.REPO_URL),
        )
    )
    links.add(
        common.row(
            T("about.changelog"),
            T("about.changelog_sub"),
            "document-open-recent-symbolic",
            activatable=True,
            callback=window.open_changelog,
        )
    )
    links.add(
        common.row(
            T("about.microg"),
            catalog.MICROG_PAGE,
            "web-browser-symbolic",
            activatable=True,
            callback=lambda: common.open_url(catalog.MICROG_PAGE),
        )
    )
    links.add(
        common.row(
            T("about.revanced"),
            catalog.REVANCED_PAGE,
            "web-browser-symbolic",
            activatable=True,
            callback=lambda: common.open_url(catalog.REVANCED_PAGE),
        )
    )
    common.add(box, links)

    info = common.group(T("about.info"))
    info.add(common.row(T("about.license"), "GPL-3.0-or-later", "text-x-generic-symbolic"))
    info.add(common.row(T("about.tech"), "Python · GTK 4 · Libadwaita", "application-x-executable-symbolic"))
    info.add(
        common.row(
            T("about.tools_title"),
            T("about.tools_sub"),
            "system-software-install-symbolic",
        )
    )
    info.add(common.row(T("about.fedora"), "Fedora 45 · GNOME", "computer-symbolic"))
    common.add(box, info)

    maintenance = common.group(T("about.maintenance"), T("about.maintenance_sub"))
    check_row = common.row(T("manager.check"), T("manager.check_sub"), "view-refresh-symbolic")
    check_row.add_suffix(common.text_button(T("action.check"), lambda: window.check_app_update()))
    maintenance.add(check_row)
    update_row = common.row(T("manager.update_app"), T("manager.update_app_sub"), "folder-download-symbolic")
    update_row.add_suffix(common.text_button(T("action.update"), window.update_app, suggested=True))
    maintenance.add(update_row)
    uninstall_row = common.row(T("manager.uninstall_app"), T("manager.uninstall_app_sub"), "user-trash-symbolic")
    uninstall_row.add_suffix(
        common.text_button(T("action.uninstall"), window.confirm_uninstall_self, destructive=True)
    )
    maintenance.add(uninstall_row)
    common.add(box, maintenance)

    credits = common.group(T("about.credits"), T("about.credits_sub"))
    credits.add(common.row(T("about.author"), "nexgen999", "avatar-default-symbolic"))
    common.add(box, credits)

    return common.page(
        window, T("section.about"), common.scroller(box), refresh=window.refresh_section
    )
