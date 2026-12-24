"""Sections de la barre latérale (groupe 1 : accueil, 2 : modules, 3 : à propos)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Section:
    id: str
    label_key: str
    icon: str
    group: int


SECTIONS: tuple[Section, ...] = (
    Section("home", "section.home", "go-home-symbolic", 1),
    Section("install", "section.install", "system-software-install-symbolic", 2),
    Section("apps", "section.apps", "application-x-addon-symbolic", 2),
    Section("tweaks", "section.tweaks", "emblem-system-symbolic", 2),
    Section("catalog", "section.catalog", "starred-symbolic", 2),
    Section("downloads", "section.downloads", "folder-download-symbolic", 2),
    Section("files", "section.files", "folder-symbolic", 2),
    Section("settings", "section.settings", "preferences-system-symbolic", 2),
    Section("about", "section.about", "help-about-symbolic", 3),
)
