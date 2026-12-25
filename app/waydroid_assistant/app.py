"""Point d'entrée GTK4 / Libadwaita de PS5 Fedora - Waydroid Assistant."""

from __future__ import annotations

import argparse
import os
import sys
import time
import traceback

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gio, Gtk  # noqa: E402

from . import i18n, paths  # noqa: E402
from .theme import ThemeSync  # noqa: E402
from .window import MainWindow  # noqa: E402


def log_crash(details: str) -> None:
    """Écrit la trace d'erreur dans le journal de lancement."""
    try:
        paths.ensure_dirs()
        with paths.LAUNCH_LOG.open("a", encoding="utf-8") as handle:
            handle.write(f"---- {time.strftime('%Y-%m-%d %H:%M:%S')} ----\n{details}\n")
    except OSError:
        pass


class WaydroidAssistantApplication(Adw.Application):
    def __init__(self, initial_page: str | None = None, update_enabled: bool = True) -> None:
        super().__init__(
            application_id=paths.APP_ID,
            # NON_UNIQUE : chaque lancement ouvre sa propre fenêtre (après une mise à
            # jour, la nouvelle version ne reste pas bloquée sur l'ancienne instance).
            flags=Gio.ApplicationFlags.NON_UNIQUE,
        )
        self.window: MainWindow | None = None
        self.initial_page = initial_page
        self.update_enabled = update_enabled
        self.failed = False

    def do_activate(self) -> None:  # noqa: N802 - API GTK
        try:
            self._activate()
        except Exception:
            details = traceback.format_exc()
            log_crash(details)
            print(details, file=sys.stderr)
            self.failed = True
            self.quit()

    def _activate(self) -> None:
        paths.ensure_dirs()
        config = paths.load_config()
        i18n.set_language(str(config.get("language") or "fr"))
        theme = ThemeSync()
        theme.apply(config)
        try:
            Gtk.Window.set_default_icon_name(paths.APP_SLUG)
        except Exception:  # noqa: BLE001 - icône facultative
            pass
        if self.window is None:
            self.window = MainWindow(
                self,
                config,
                theme,
                initial_page=self.initial_page,
                update_enabled=self.update_enabled,
            )
        self.window.present()
        self.window.prompt_language()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog=paths.APP_SLUG,
        description="Assistant d'installation et de gestion de Waydroid pour Fedora 45.",
    )
    parser.add_argument("--version", action="store_true", help="affiche la version et quitte")
    parser.add_argument(
        "--page",
        default=os.environ.get("PS5WA_PAGE", ""),
        help="page à ouvrir au démarrage (home, install, apps, tweaks, catalog, downloads, files, settings, about)",
    )
    parser.add_argument(
        "--no-update",
        action="store_true",
        help="ne pas vérifier les mises à jour au lancement",
    )
    args, remaining = parser.parse_known_args(argv)

    if args.version:
        print(paths.APP_VERSION)
        return 0

    try:
        config = paths.load_config()
    except Exception:  # noqa: BLE001 - configuration illisible
        config = dict(paths.DEFAULT_CONFIG)
    # Thème forcé dans l'application : ignorer un GTK_THEME sombre du bureau
    # (Libadwaita choisit alors lui-même la variante claire ou sombre).
    if str(config.get("theme") or "system") in ("light", "dark"):
        os.environ.pop("GTK_THEME", None)
        os.environ.pop("GTK_THEME_DARK", None)

    application = WaydroidAssistantApplication(
        initial_page=args.page or None,
        update_enabled=not args.no_update,
    )
    try:
        code = application.run([sys.argv[0], *remaining])
    except Exception:
        details = traceback.format_exc()
        log_crash(details)
        print(details, file=sys.stderr)
        return 1
    return 1 if application.failed else int(code or 0)


if __name__ == "__main__":
    raise SystemExit(main())
