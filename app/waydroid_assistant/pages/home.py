"""Accueil : identité de l'application, état Waydroid, accès rapides et MAJ."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk  # noqa: E402

from .. import paths  # noqa: E402
from ..i18n import T  # noqa: E402
from . import common  # noqa: E402


def build(window) -> Adw.NavigationPage:
    box = common.column(16)
    box.append(_hero(window))
    box.append(_quick(window))
    box.append(_state_group(window))
    box.append(_updates_group(window))
    box.append(_activity_group(window))
    return common.page(window, T("section.home"), common.scroller(box), refresh=window.refresh_section)


# ---------------------------------------------------------------------- bandeau


def _hero(window) -> Gtk.Widget:
    state = window.waydroid_state()
    card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    card.set_halign(Gtk.Align.CENTER)
    card.set_margin_top(18)
    card.set_margin_bottom(6)
    card.set_margin_start(12)
    card.set_margin_end(12)

    icon_file = paths.ICONS_DIR / "256" / f"{paths.APP_SLUG}.png"
    if not icon_file.is_file():
        icon_file = paths.ICONS_DIR / "128" / f"{paths.APP_SLUG}.png"
    if not icon_file.is_file():
        icon_file = paths.ICONS_DIR / f"{paths.APP_SLUG}.png"
    if icon_file.is_file():
        image = Gtk.Image.new_from_file(str(icon_file))
        image.set_pixel_size(112)
        image.set_halign(Gtk.Align.CENTER)
        card.append(image)

    title = Gtk.Label(
        label=paths.APP_NAME,
        wrap=True,
        use_markup=False,
        justify=Gtk.Justification.CENTER,
        halign=Gtk.Align.CENTER,
    )
    title.add_css_class("wda-hero-title")
    card.append(title)
    subtitle = Gtk.Label(
        label=T("home.hero_sub", version=paths.APP_VERSION),
        wrap=True,
        use_markup=False,
        justify=Gtk.Justification.CENTER,
        halign=Gtk.Align.CENTER,
        css_classes=["caption", "dim-label"],
    )
    card.append(subtitle)

    pills = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, halign=Gtk.Align.CENTER)
    installed = bool(state.get("installed"))
    pills.append(
        common.pill(
            T("home.pill.installed") if installed else T("home.pill.not_installed"),
            "ok" if installed else "muted",
        )
    )
    service_active = str(state.get("service") or "").lower() == "active"
    pills.append(
        common.pill(
            T("home.pill.service_on") if service_active else T("home.pill.service_off"),
            "ok" if service_active else "muted",
        )
    )
    if state.get("session"):
        session_on = str(state.get("session")).upper() == "RUNNING"
        pills.append(
            common.pill(
                T("home.pill.session_on") if session_on else T("home.pill.session_off"),
                "installed" if session_on else "muted",
            )
        )
    card.append(pills)
    return card


# ------------------------------------------------------------------ accès rapides


def _quick(window) -> Gtk.Widget:
    wrapper = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    wrapper.set_margin_start(12)
    wrapper.set_margin_end(12)
    heading = Gtk.Label(label=T("home.quick"), xalign=0, use_markup=False)
    heading.add_css_class("title-4")
    wrapper.append(heading)
    cards = [
        (
            "system-software-install-symbolic",
            T("home.card.install"),
            T("home.card.install_sub"),
            lambda: window.select_section("install"),
        ),
        (
            "application-x-addon-symbolic",
            T("home.card.apk"),
            T("home.card.apk_sub"),
            lambda: window.select_section("apps"),
        ),
        (
            "emblem-system-symbolic",
            T("home.card.tweaks"),
            T("home.card.tweaks_sub"),
            lambda: window.select_section("tweaks"),
        ),
        (
            "starred-symbolic",
            T("home.card.catalog"),
            T("home.card.catalog_sub"),
            lambda: window.select_section("catalog"),
        ),
        (
            "folder-download-symbolic",
            T("home.card.downloads"),
            T("home.card.downloads_sub"),
            lambda: window.select_section("downloads"),
        ),
        (
            "folder-symbolic",
            T("home.card.files"),
            T("home.card.files_sub"),
            lambda: window.select_section("files"),
        ),
    ]
    wrapper.append(common.hub_grid(cards))
    return wrapper


# ----------------------------------------------------------------------- état


def _state_group(window) -> Adw.PreferencesGroup:
    state = window.waydroid_state()
    group = common.group(T("home.state"), T("home.state_sub"))
    installed = bool(state.get("installed"))
    version = str(state.get("package_version") or "")
    package_row = common.row(
        T("home.state.package"),
        T("home.state.package_sub", version=version) if installed and version else T("home.state.package_none"),
        "system-software-install-symbolic",
    )
    package_row.add_suffix(
        common.pill(T("state.installed") if installed else T("state.absent"), "ok" if installed else "muted")
    )
    group.add(package_row)

    service = str(state.get("service") or "inactive")
    service_row = common.row(
        T("home.state.service"),
        T("home.state.service_sub", name=waydroid_service_name()),
        "emblem-system-symbolic",
    )
    active = service.lower() == "active"
    service_row.add_suffix(
        common.pill(T("state.active") if active else T("state.inactive"), "ok" if active else "muted")
    )
    group.add(service_row)

    session = str(state.get("session") or "")
    session_row = common.row(T("home.state.session"), session or "—", "media-playback-start-symbolic")
    if session:
        session_on = session.upper() == "RUNNING"
        session_row.add_suffix(
            common.pill(T("state.running") if session_on else T("state.stopped"), "installed" if session_on else "muted")
        )
    else:
        session_row.add_suffix(common.pill(T("state.unknown"), "muted"))
    group.add(session_row)

    image = str(state.get("vendor_type") or "") or str(state.get("layer") or "")
    group.add(
        common.row(
            T("home.state.image"),
            image or T("home.state.image_unknown"),
            "drive-harddisk-symbolic",
        )
    )
    return group


def waydroid_service_name() -> str:
    from .. import waydroid

    return waydroid.SERVICE


# -------------------------------------------------------------------- mises à jour


def _updates_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("home.updates"), T("home.updates_app_sub"))
    group.add(common.row(T("manager.version"), paths.APP_VERSION, "document-save-symbolic"))

    update = window.app_update
    available_row = common.row(T("manager.available"), "", "view-refresh-symbolic")
    if update and update.available:
        available_row.set_subtitle(T("manager.update_found", version=update.version))
        available_row.add_suffix(common.pill(T("state.update_available"), "update"))
    else:
        available_row.set_subtitle(T("manager.up_to_date"))
        available_row.add_suffix(common.pill(T("state.up_to_date"), "muted"))
    group.add(available_row)

    check_row = common.row(T("manager.check"), T("manager.check_sub"), "view-refresh-symbolic")
    check_row.add_suffix(common.text_button(T("action.check"), lambda: window.check_app_update()))
    group.add(check_row)

    update_row = common.row(T("manager.update_app"), T("manager.update_app_sub"), "folder-download-symbolic")
    update_row.add_suffix(common.text_button(T("action.update"), window.update_app, suggested=True))
    group.add(update_row)

    group.add(
        common.row(
            T("home.changelog_title"),
            T("home.changelog_row_sub", version=paths.APP_VERSION),
            "document-open-recent-symbolic",
            activatable=True,
            callback=window.open_changelog,
        )
    )
    group.add(
        common.row(
            T("home.repo_row"),
            paths.REPO_URL,
            "web-browser-symbolic",
            activatable=True,
            callback=lambda: common.open_url(paths.REPO_URL),
        )
    )
    return group


# ------------------------------------------------------------------- activité


def _activity_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("home.activity"), T("home.activity_sub"))
    entries = list(reversed(getattr(window, "activity", [])[-8:]))
    if not entries:
        group.add(
            common.row(T("home.activity_empty"), T("home.activity_empty_sub"), "document-open-recent-symbolic")
        )
        return group
    for entry in entries:
        group.add(common.row(str(entry.get("title", "")), str(entry.get("time", "")), "emblem-ok-symbolic"))
    return group
