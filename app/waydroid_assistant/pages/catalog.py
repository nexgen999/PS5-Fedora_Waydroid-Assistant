"""Catalogue : MicroG RE et ReVanced (variantes universelles / Waydroid)."""

from __future__ import annotations

import threading

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, GLib, Gtk  # noqa: E402

from .. import catalog  # noqa: E402
from ..downloads import format_size  # noqa: E402
from ..i18n import T  # noqa: E402
from . import common  # noqa: E402


def build(window) -> Adw.NavigationPage:
    box = common.column()
    loading = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, halign=Gtk.Align.CENTER)
    spinner = Gtk.Spinner(valign=Gtk.Align.CENTER)
    spinner.start()
    loading.append(spinner)
    loading.append(Gtk.Label(label=T("catalog.loading"), use_markup=False))
    content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
    box.append(loading)
    box.append(content)

    def render(microg, microg_error: str, revanced, revanced_error: str) -> bool:
        try:
            spinner.stop()
        except (AttributeError, TypeError):
            pass
        loading.set_visible(False)
        child = content.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            content.remove(child)
            child = nxt
        content.append(_microg_group(window, microg, microg_error))
        content.append(_revanced_group(window, revanced, revanced_error))
        return False

    def worker() -> None:
        microg = None
        microg_error = ""
        revanced = None
        revanced_error = ""
        try:
            microg = catalog.fetch_microg()
        except Exception as exc:  # noqa: BLE001 - erreur réseau affichée
            microg_error = str(exc)
        try:
            revanced = catalog.fetch_revanced()
        except Exception as exc:  # noqa: BLE001
            revanced_error = str(exc)
        GLib.idle_add(render, microg, microg_error, revanced, revanced_error)

    threading.Thread(target=worker, daemon=True).start()
    return common.page(window, T("section.catalog"), common.scroller(box, 940), refresh=window.refresh_section)


# ------------------------------------------------------------------- MicroG RE


def _microg_group(window, release, error: str) -> Adw.PreferencesGroup:
    group = common.group(T("catalog.microg_group"), T("catalog.microg_desc"))
    group.add(
        common.row(
            T("catalog.microg_hint_title"),
            T("catalog.microg_hint"),
            "dialog-information-symbolic",
        )
    )
    if error and release is None:
        row = common.row(T("catalog.microg_error"), error, "dialog-warning-symbolic")
        row.add_suffix(
            common.text_button(T("action.retry"), window.refresh_current, icon="view-refresh-symbolic")
        )
        group.add(row)
        return group
    if release is None:
        group.add(common.row(T("catalog.microg_error"), T("catalog.microg_empty"), "dialog-warning-symbolic"))
        return group

    recommended = release.recommended
    main_row = common.row(
        T("catalog.microg_title", version=release.version),
        T("catalog.microg_sub", version=release.version),
        icon=None,
    )
    main_row.add_prefix(common.avatar("MicroG", 40))
    if recommended is not None:
        main_row.add_suffix(
            common.text_button(
                T("catalog.microg_install"),
                lambda: _enqueue(window, recommended.url, recommended.name, "MicroG RE", release.version, recommended.size, True),
                suggested=True,
                icon="system-software-install-symbolic",
                tooltip=T("catalog.microg_install_tip"),
            )
        )
    else:
        main_row.add_suffix(common.pill(T("catalog.no_variant"), "muted"))
    group.add(main_row)

    if release.variants:
        expander = Adw.ExpanderRow(
            title=T("catalog.microg_variants"),
            subtitle=T("catalog.microg_variants_sub", count=len(release.variants)),
            use_markup=False,
        )
        for variant in release.variants:
            label = T(variant.label_key)
            subtitle = f"{format_size(variant.size)} · {variant.name}"
            vrow = common.row(label, subtitle, "package-x-generic-symbolic")
            if not variant.compatible:
                vrow.add_suffix(common.pill(T("catalog.arm_only"), "muted"))
            vrow.add_suffix(
                common.suffix_button(
                    "folder-download-symbolic",
                    T("catalog.download"),
                    lambda variant=variant, release=release: _enqueue(
                        window, variant.url, variant.name, "MicroG RE", release.version, variant.size, False
                    ),
                )
            )
            if variant.compatible:
                vrow.add_suffix(
                    common.suffix_button(
                        "system-software-install-symbolic",
                        T("catalog.download_install"),
                        lambda variant=variant, release=release: _enqueue(
                            window, variant.url, variant.name, "MicroG RE", release.version, variant.size, True
                        ),
                        suggested=variant is recommended,
                    )
                )
            expander.add_row(vrow)
        group.add(expander)
    group.add(
        common.row(
            T("catalog.microg_repo"),
            catalog.MICROG_PAGE,
            "web-browser-symbolic",
            activatable=True,
            callback=lambda: common.open_url(catalog.MICROG_PAGE),
        )
    )
    return group


# -------------------------------------------------------------------- ReVanced


def _revanced_group(window, apps, error: str) -> Adw.PreferencesGroup:
    group = common.group(T("catalog.revanced_group"), T("catalog.revanced_desc"))
    group.add(
        common.row(
            T("catalog.revanced_hint_title"),
            T("catalog.revanced_hint"),
            "dialog-information-symbolic",
        )
    )
    if error and apps is None:
        row = common.row(T("catalog.revanced_error"), error, "dialog-warning-symbolic")
        row.add_suffix(
            common.text_button(T("action.retry"), window.refresh_current, icon="view-refresh-symbolic")
        )
        group.add(row)
        return group
    if not apps:
        group.add(common.row(T("catalog.empty"), T("catalog.empty_sub"), "starred-symbolic"))
        return group

    search = Gtk.SearchEntry(placeholder_text=T("catalog.search_placeholder"), max_width_chars=26, valign=Gtk.Align.CENTER)
    try:
        group.set_header_suffix(search)
    except AttributeError:  # libadwaita < 1.4
        pass

    expanders: list[tuple[Adw.ExpanderRow, str, str]] = []
    for entry in apps:
        subtitle = T("catalog.variants_count", count=len(entry.variants))
        if entry.needs_microg:
            subtitle += " · " + T("catalog.needs_microg")
        expander = Adw.ExpanderRow(title=entry.name, subtitle=subtitle, use_markup=False)
        expander.add_prefix(common.avatar(entry.name, 36, small=True))
        for variant in entry.variants:
            mask = T("catalog.variant_sub", arch=T(f"catalog.arch.{variant.arch}"), channel=T(f"catalog.channel.{variant.channel}"))
            vrow = common.row(
                variant.title,
                f"{mask} · {format_size(variant.size)}",
                None,
            )
            vrow.add_suffix(
                common.suffix_button(
                    "folder-download-symbolic",
                    T("catalog.download"),
                    lambda variant=variant, entry=entry: _enqueue(
                        window,
                        variant.url,
                        variant.filename,
                        "ReVanced",
                        f"{entry.name} {variant.title}",
                        variant.size,
                        False,
                    ),
                )
            )
            vrow.add_suffix(
                common.suffix_button(
                    "system-software-install-symbolic",
                    T("catalog.download_install"),
                    lambda variant=variant, entry=entry: _enqueue(
                        window,
                        variant.url,
                        variant.filename,
                        "ReVanced",
                        f"{entry.name} {variant.title}",
                        variant.size,
                        True,
                    ),
                    suggested=True,
                )
            )
            expander.add_row(vrow)
        group.add(expander)
        expanders.append((expander, entry.name.casefold(), entry.slug.casefold()))

    def on_search(entry_widget: Gtk.SearchEntry) -> None:
        query = entry_widget.get_text().strip().casefold()
        for expander, name, slug in expanders:
            try:
                expander.set_visible(not query or query in name or query in slug)
            except (AttributeError, TypeError):
                pass

    search.connect("search-changed", lambda *_: on_search(search))
    group.add(
        common.row(
            T("catalog.revanced_repo"),
            catalog.REVANCED_PAGE,
            "web-browser-symbolic",
            activatable=True,
            callback=lambda: common.open_url(catalog.REVANCED_PAGE),
        )
    )
    return group


def _enqueue(window, url, filename, source: str, version: str, size: int, auto_install: bool) -> None:
    item = window.download_apk(
        url,
        filename,
        source=source,
        version=version,
        size=size,
        auto_install=auto_install,
    )
    if item is None:
        return
    if auto_install:
        window.toast(T("downloads.enqueued_install", name=item.name))
    else:
        window.toast(T("downloads.enqueued", name=item.name))
