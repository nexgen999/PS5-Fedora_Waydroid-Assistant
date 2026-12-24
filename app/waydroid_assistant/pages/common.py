"""Composants d'interface partagés par les pages (Libadwaita)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gio, GLib, Gtk  # noqa: E402

from ..i18n import T  # noqa: E402
from ..runner import display_command  # noqa: E402


# --------------------------------------------------------------------- pages


def page(
    window,
    title: str,
    content: Gtk.Widget,
    subtitle: str = "",
    end_widgets: list[Gtk.Widget] | None = None,
    refresh: Callable | None = None,
    on_refresh: Callable | None = None,
) -> Adw.NavigationPage:
    """Page de navigation avec barre de titre : retour, boutons de fenêtre, terminal."""
    toolbar = Adw.ToolbarView()
    header = Adw.HeaderBar()
    controls = getattr(Gtk, "WindowControls", None)
    if controls is not None:
        header.set_show_start_title_buttons(False)
        header.set_show_end_title_buttons(False)
        header.pack_end(controls(side=Gtk.PackType.END))
    if subtitle:
        header.set_title_widget(Adw.WindowTitle(title=title, subtitle=subtitle))
    else:
        label = Gtk.Label(label=title, use_markup=False)
        label.add_css_class("title")
        header.set_title_widget(label)
    if window is not None:
        header.pack_end(window.make_terminal_button())
        # En haut de chaque page : bouton de mise à jour, version, changelog.
        for widget in window.header_widgets():
            header.pack_end(widget)
    header_refresh = on_refresh or refresh
    if header_refresh is not None:
        refresh_button = Gtk.Button(
            icon_name="view-refresh-symbolic", tooltip_text=T("action.refresh"), valign=Gtk.Align.CENTER
        )
        refresh_button.add_css_class("flat")
        refresh_button.connect("clicked", lambda *_: header_refresh())
        header.pack_end(refresh_button)
    for widget in end_widgets or []:
        header.pack_end(widget)
    toolbar.add_top_bar(header)
    toolbar.set_content(content)
    nav_page = Adw.NavigationPage(child=toolbar, title=title)
    if refresh is not None:
        nav_page.refresh_callback = refresh  # type: ignore[attr-defined]
    return nav_page


class _PrefsBox(Gtk.Box):
    """Conteneur des pages de réglages : groupes dans une largeur commune (900 px)."""

    def __init__(self) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        self.set_margin_top(18)
        self.set_margin_bottom(28)
        self.set_margin_start(18)
        self.set_margin_end(18)

    def add(self, group: Gtk.Widget) -> None:
        self.append(group)


def preferences_page() -> _PrefsBox:
    return _PrefsBox()


def group(title: str | None = None, description: str | None = None) -> Adw.PreferencesGroup:
    kwargs: dict[str, str] = {}
    if title:
        kwargs["title"] = title
    if description:
        kwargs["description"] = description
    return Adw.PreferencesGroup(**kwargs)


def row(
    title: str,
    subtitle: str = "",
    icon: str | None = None,
    *,
    activatable: bool = False,
    callback: Callable | None = None,
) -> Adw.ActionRow:
    # Les titres et sous-titres sont du texte brut (URL avec &, <…) : pas de markup.
    action_row = Adw.ActionRow()
    action_row.set_use_markup(False)
    action_row.set_title(title)
    action_row.set_subtitle(subtitle)
    if icon:
        action_row.add_prefix(Gtk.Image.new_from_icon_name(icon))
    if activatable:
        action_row.set_activatable(True)
        if callback:
            action_row.connect("activated", lambda *_: callback())
    return action_row


def suffix_button(
    icon: str,
    tooltip: str,
    callback: Callable,
    *,
    suggested: bool = False,
    destructive: bool = False,
) -> Gtk.Button:
    button = Gtk.Button(icon_name=icon, tooltip_text=tooltip, valign=Gtk.Align.CENTER)
    button.add_css_class("flat")
    if suggested:
        button.add_css_class("suggested-action")
    if destructive:
        button.add_css_class("destructive-action")
    button.connect("clicked", lambda *_: callback())
    return button


def text_button(
    label: str,
    callback: Callable,
    *,
    suggested: bool = False,
    destructive: bool = False,
    tooltip: str | None = None,
    icon: str | None = None,
) -> Gtk.Button:
    button = Gtk.Button(valign=Gtk.Align.CENTER, tooltip_text=tooltip)
    if icon:
        content = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        content.append(Gtk.Image.new_from_icon_name(icon))
        content.append(Gtk.Label(label=label, use_markup=False))
        button.set_child(content)
        button.set_tooltip_text(tooltip or label)
    else:
        button.set_label(label)
        if tooltip:
            button.set_tooltip_text(tooltip)
    if suggested:
        button.add_css_class("suggested-action")
    if destructive:
        button.add_css_class("destructive-action")
    button.connect("clicked", lambda *_: callback())
    return button


def pill(text: str, *classes: str) -> Gtk.Label:
    """Pastille arrondie pour un état ou une source."""
    label = Gtk.Label(label=text, valign=Gtk.Align.CENTER, use_markup=False)
    label.add_css_class("wda-pill")
    for css in classes:
        if css:
            label.add_css_class(css)
    return label


def dropdown(options: list[str], active: int, on_select: Callable[[int], None]) -> Gtk.DropDown:
    widget = Gtk.DropDown.new_from_strings(options)
    try:
        widget.set_selected(active if 0 <= active < len(options) else 0)
    except (AttributeError, TypeError):
        pass
    widget.set_valign(Gtk.Align.CENTER)
    widget.connect("notify::selected", lambda drop, _param: on_select(int(drop.get_selected())))
    return widget


def switch(active: bool, on_change: Callable[[bool], None]) -> Gtk.Switch:
    widget = Gtk.Switch(active=active, valign=Gtk.Align.CENTER)
    widget.connect("notify::active", lambda sw, _param: on_change(bool(sw.get_active())))
    return widget


def entry(text: str = "", placeholder: str = "", width_chars: int = 12) -> Gtk.Entry:
    widget = Gtk.Entry(
        text=text,
        placeholder_text=placeholder,
        valign=Gtk.Align.CENTER,
        width_chars=width_chars,
        max_width_chars=max(width_chars, 40),
        max_length=255,
    )
    return widget


def avatar(name: str, size: int = 44, small: bool = False) -> Gtk.Label:
    """Pastille colorée avec l'initiale du nom (remplace une icône absente)."""
    letter = next((char for char in name if char.isalnum()), "?")
    index = sum(ord(char) for char in name) % 8
    label = Gtk.Label(label=letter.upper(), halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, use_markup=False)
    label.add_css_class("wda-avatar")
    label.add_css_class(f"av{index}")
    if small:
        label.add_css_class("wda-avatar-small")
    label.set_size_request(size, size)
    return label


def clamp(content: Gtk.Widget, maximum: int = 820) -> Adw.Clamp:
    widget = Adw.Clamp(maximum_size=maximum, tightening_threshold=600)
    widget.set_child(content)
    return widget


def scroller(content: Gtk.Widget, maximum: int = 900) -> Gtk.ScrolledWindow:
    scrolled = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
    scrolled.set_child(clamp(content, maximum))
    return scrolled


def column(spacing: int = 18) -> Gtk.Box:
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing)
    box.set_margin_top(6)
    box.set_margin_bottom(24)
    return box


def add(box: Gtk.Box, widget: Gtk.Widget, margin: int = 18) -> None:
    widget.set_margin_start(margin)
    widget.set_margin_end(margin)
    box.append(widget)


def empty_state(icon: str, title: str, subtitle: str = "") -> Gtk.Widget:
    """Bloc centré affiché quand une liste est vide."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER)
    box.set_margin_top(36)
    box.set_margin_bottom(36)
    box.set_margin_start(24)
    box.set_margin_end(24)
    image = Gtk.Image.new_from_icon_name(icon)
    image.set_pixel_size(56)
    image.add_css_class("dim-label")
    box.append(image)
    heading = Gtk.Label(label=title, justify=Gtk.Justification.CENTER, wrap=True, use_markup=False)
    heading.add_css_class("title-4")
    box.append(heading)
    if subtitle:
        text = Gtk.Label(label=subtitle, justify=Gtk.Justification.CENTER, wrap=True, max_width_chars=60, use_markup=False)
        text.add_css_class("dim-label")
        box.append(text)
    return box


def notice(icon: str, text: str) -> Gtk.Widget:
    """Bandeau d'information (outil absent, remarque importante)."""
    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
    box.add_css_class("card")
    box.set_margin_start(12)
    box.set_margin_end(12)
    image = Gtk.Image.new_from_icon_name(icon)
    image.set_margin_start(12)
    image.set_margin_top(10)
    image.set_margin_bottom(10)
    image.set_valign(Gtk.Align.CENTER)
    box.append(image)
    label = Gtk.Label(label=text, xalign=0, wrap=True, hexpand=True, margin_top=10, margin_bottom=10, margin_end=12, use_markup=False)
    box.append(label)
    return box


def command_preview(argv: list[str], root: bool = False) -> str:
    """Commande affichée sous une ligne : « $ sudo … »."""
    return "$ " + display_command(argv, root)


# -------------------------------------------------------------------- actions


def confirm(
    window,
    heading: str,
    body: str,
    action_label: str,
    callback: Callable,
    *,
    destructive: bool = True,
) -> None:
    """Boîte de dialogue de confirmation (Adw.AlertDialog)."""
    dialog = Adw.AlertDialog(heading=heading, body=body)
    dialog.add_response("cancel", T("action.cancel"))
    dialog.add_response("confirm", action_label)
    appearance = Adw.ResponseAppearance.DESTRUCTIVE if destructive else Adw.ResponseAppearance.SUGGESTED
    dialog.set_response_appearance("confirm", appearance)
    dialog.set_default_response("cancel")
    dialog.set_close_response("cancel")

    def on_response(_dialog, response: str) -> None:
        if response == "confirm":
            callback()

    dialog.connect("response", on_response)
    dialog.present(window)


def open_url(url: str) -> None:
    try:
        Gio.AppInfo.launch_default_for_uri(url, None)
    except (GLib.Error, TypeError):
        try:
            subprocess.Popen(["xdg-open", url])
        except OSError:
            pass


def open_folder(path: Path) -> None:
    open_url(path.expanduser().as_uri())


# ------------------------------------------------------------------ menus hub


def hub_card(icon: str, title: str, subtitle: str, callback: Callable) -> Gtk.FlowBoxChild:
    """Grande carte cliquable : icône, titre, courte description."""
    button = Gtk.Button()
    button.add_css_class("wda-hub-card")
    button.set_hexpand(True)
    button.set_vexpand(True)
    button.set_valign(Gtk.Align.FILL)

    content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    holder = Gtk.Box(halign=Gtk.Align.START, valign=Gtk.Align.CENTER)
    holder.add_css_class("wda-hub-icon")
    holder.set_size_request(54, 54)
    image = Gtk.Image.new_from_icon_name(icon)
    image.set_pixel_size(30)
    image.set_halign(Gtk.Align.CENTER)
    image.set_valign(Gtk.Align.CENTER)
    image.set_hexpand(True)
    image.set_vexpand(True)
    holder.append(image)
    content.append(holder)

    heading = Gtk.Label(label=title, xalign=0, wrap=True, hexpand=True, use_markup=False)
    heading.add_css_class("heading")
    content.append(heading)

    text = Gtk.Label(label=subtitle, xalign=0, wrap=True, lines=3, max_width_chars=34, hexpand=True, vexpand=True, use_markup=False)
    text.add_css_class("caption")
    text.add_css_class("dim-label")
    content.append(text)
    button.set_child(content)
    button.set_tooltip_text(title)
    button.connect("clicked", lambda *_: callback())

    child = Gtk.FlowBoxChild()
    child.set_child(button)
    child.set_focusable(False)
    return child


def hub_grid(cards: list[tuple[str, str, str, Callable]], max_columns: int = 3) -> Gtk.FlowBox:
    """Grille de cartes : (icône, titre, sous-titre, action)."""
    flow = Gtk.FlowBox()
    flow.set_selection_mode(Gtk.SelectionMode.NONE)
    flow.set_homogeneous(True)
    flow.set_valign(Gtk.Align.START)
    flow.set_max_children_per_line(max_columns)
    flow.set_min_children_per_line(1)
    flow.set_column_spacing(12)
    flow.set_row_spacing(12)
    for icon, title, subtitle, callback in cards:
        flow.append(hub_card(icon, title, subtitle, callback))
    return flow
