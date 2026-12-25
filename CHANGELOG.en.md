<p align="center">
  <img src="app/icons/128/ps5-waydroid-assistant.png" width="88" alt="PS5 Fedora - Waydroid Assistant icon">
</p>

<h1 align="center">Changelog</h1>

<p align="center">
  <b>PS5 Fedora - Waydroid Assistant</b> — version history, in English.<br>
  French version: <a href="CHANGELOG.md">CHANGELOG.md</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-0.2.1-3C6EB4" alt="Version 0.2.1">
  <img src="https://img.shields.io/badge/languages-8-3C6EB4" alt="8 languages">
  <img src="https://img.shields.io/badge/Fedora-45-51A2DA?logo=fedora&logoColor=white" alt="Fedora 45">
  <img src="https://img.shields.io/badge/GTK4-Libadwaita-4A86CF" alt="GTK4 and Libadwaita">
  <img src="https://img.shields.io/badge/license-GPL--3.0--or--later-3C6EB4" alt="GPL-3.0-or-later license">
  <img src="https://img.shields.io/badge/repository-GitHub-181717?logo=github" alt="GitHub repository">
</p>

---

## 0.2.1 - 2026-12-25

### New features and fixes

- **Bilingual popup**: the language choice window at first launch is in French and English (title, message and Continuer / Continue button), because the language is not chosen yet.
- **Dynamic texts translated into all 8 languages**: terminal messages (`run.*`), update messages (`updater.*`), network errors (`net.*`), the stop button (`task.stop_requested`), file sizes (`size.*`: o/Ko/Mo/Go, B/KB/MB/GB…) and interrupted downloads (`downloads.interrupted`) now use the language files. The old `_L` helper (French/English only) is removed: all texts follow the chosen language.
- **Review of the 6 new languages**: translations fixed and shortened for the interface (section titles, buttons, pills, dialog titles) in Spanish, German, Italian, Portuguese, Russian and Chinese.

---

## 0.2.0 - 2026-12-25

### New features

- **Language choice at first launch**: a dialog opens on first launch and offers the eight available languages. The choice is saved in `~/.config/ps5-waydroid-assistant/config.json` (key `language_chosen`) and the dialog does not come back. The language can still be changed in **Settings → Language**.
- **Eight languages**: French, English, Spanish, German, Italian, Portuguese, Russian and Simplified Chinese (`app/langs/es.json`, `de.json`, `it.json`, `pt.json`, `ru.json`, `zh.json`). Each file has every application key. Dynamic texts without a dedicated entry fall back to English.
- **Settings → Language**: the drop-down lists the eight languages under their native names.

---

## 0.1.3 - 2026-12-24

### Fixes

- **Icons**: the files were named `waydroid-assistant.png` while the installer and the application look for `ps5-waydroid-assistant.png`. The icons were not installed: not in the menu, dock, home page or About. They are renamed and installed in every size (48 to 512 px), with the old name accepted as a fallback by `install.sh`.
- **Home**: the icon and title are centered, with the subtitle and status pills; the grey panel stays removed.
- **Sidebar**: the terminal button is removed from the sidebar header (it stays at the top right of pages).
- **About**: the application icon (112 px) is shown above the name.

---

## 0.1.2 - 2026-12-24

### New features and fixes

- **Home**: the application icon is shown large on the home page, without the grey panel around the title; the title, version and status pills are still shown.
- **Default application icon**: the `.desktop` file is installed as `io.github.nexgen999.WaydroidAssistant.desktop`, matching the application ID. The dock, window switcher and application menu now find the application icon.
- **Top update button**: one click on the update icon installs the new version directly (no confirmation), then the application restarts by itself when installation finishes (`--no-update` to avoid a loop). Automatic update at launch does the same.
- **Uninstall**: the old `.desktop` file (`ps5-waydroid-assistant.desktop`) is removed too.

---

## 0.1.1 - 2026-12-24

### Fixes

- **Android files**: internal storage often belongs to root, so the application showed it as missing and Files asked for the password. The mount now uses `bindfs --mirror=<uid>` (installed with DNF if needed, fallback to `mount --bind`) so Android files belong to the user; the mini explorer and the **Open in Files** button go through that mount without a password. A message explains the situation and offers **Mount**.
- **Application menu icon**: the `.desktop` entry uses the absolute path `/usr/local/bin/ps5-waydroid-assistant` and `TryExec`, so it starts even if `/usr/local/bin` is not in the graphical PATH.
- **Launch**: removed the invalid `Gtk.Box` `wrap` property on the home page, and disabled markup for texts containing `&` (“Fixes & tweaks”, “MicroG & ReVanced”).
- **Commands and presets**: tablet / phone mode, rotation lock, `waydroid session start`, session stop then container restart after each change, **Apply changes** button, GPU software mode, firewalld, Fedora → Android share, diagnostics, Google Play certification (see version 0.1.0 for the full list).

---

## 0.1.0 - 2026-12-24

### First release

- **GTK4 / Libadwaita application** for Fedora 45 on GNOME: French and English interface (`app/langs/*.json`), light / dark / system theme, accent colour, density and built-in terminal.
- **Waydroid in one click**: install with `sudo dnf install -y waydroid`, uninstall with `sudo dnf remove -y waydroid`, package, service and session status.
- **Waydroid service**: Start, Stop and Restart buttons (`sudo systemctl start|stop|restart waydroid-container.service`) to save resources.
- **Android container** (Waydroid documentation): `sudo waydroid container start|stop|restart|freeze|unfreeze` — freeze and unfreeze the container without closing applications.
- **Android image**: `VANILLA`, `FOSS` or `GAPPS` initialization with the official OTA addresses (`https://ota.waydro.id/system` and `https://ota.waydro.id/vendor`), ROM choice with `-r lineage|bliss`, upgrade (`sudo waydroid upgrade`) and full reset with confirmation.
- **Google Play certification (GAPPS)**: read the `android_id` (`sudo waydroid shell -- sh -c "sqlite3 /data/data/*/*/gservices.db 'select value from main where name = \"android_id\";'"`), link to the official registration page and reminder to stop the session.
- **Diagnostics**: `waydroid log -n 200`, `waydroid log -c`, `sudo waydroid logcat`, `systemctl status waydroid-container --no-pager`, kernel check (`binder`, `ashmem`, `memfd`), `ip addr show`, link to the Waydroid bug tracker.
- **Applications (APK)**: install an APK with `waydroid app install`, list applications (`waydroid app list`), launch (`waydroid app launch`) and uninstall (`waydroid app remove`).
- **Fixes & tweaks**:
  - network: `sudo iptables -P FORWARD ACCEPT`, FORWARD rules display, immediate and persistent IPv4 forwarding (`/etc/sysctl.d/99-waydroid.conf`), add `waydroid0` to the firewalld `trusted` zone (`firewall-cmd --zone=trusted --add-interface=waydroid0 --permanent` then `--reload`);
  - windows: `waydroid prop set persist.waydroid.multi_windows true|false`, then `waydroid session stop` and `sudo systemctl restart waydroid-container`;
  - resolution: `persist.waydroid.width`, `persist.waydroid.height` and paddings, with presets and custom values, then session stop and container restart;
  - DPI: `sudo waydroid shell -- wm density <DPI>` with presets (160 to 420), **Original DPI** button (`wm density reset`);
  - display reset: `wm size reset`, `wm density reset`, remove `width` / `height` / padding properties, `waydroid session stop`, restart the service;
  - **tablet / phone mode**: Tablet mode (1920 × 1080, DPI 160) and Phone mode (540 × 960, DPI 240) presets that chain resolution, DPI, session stop and restart; rotation lock (`sudo waydroid shell -- settings put system accelerometer_rotation 0`, `1` to enable it again);
  - **apply changes**: `waydroid session stop` then `sudo systemctl restart waydroid-container` in one click; reminder shown at the top of the page;
  - **start the session**: `waydroid session start` button in the Waydroid page, in addition to `waydroid session stop`;
  - Android behaviour: `suspend`, `uevent`, `reverse_scrolling`, `cursor_on_subsurface`, `invert_colors`;
  - debug options: `no_presentation`, `cursor_force_shm`, `no_background_subsurface`, `use_subsurface`;
  - touch and Wi-Fi per application: `fake_touch`, `fake_wifi` (91 characters max);
  - paddings: `width_padding`, `height_padding`;
  - GPU and virtual machines: SwiftShader software mode (`ro.hardware.gralloc=default` and `ro.hardware.egl=swiftshader` in `[properties]` of `/var/lib/waydroid/waydroid.cfg`, then `sudo waydroid upgrade -o`) and return to GPU acceleration.
- **MicroG & ReVanced catalog**: one-click MicroG RE (MorpheApp) install (universal APK, download then automatic install), ReVanced / ReVanced Extended non-root catalog (FiorenMas) filtered to universal, x86_64 and x86 builds compatible with Waydroid, search, download or download + install.
- **Local download manager**: queue, progress bars, cancel, retry, delete, folder `~/.local/share/ps5-waydroid-assistant/downloads`, `downloads.json` index, one-click install of downloaded APKs.
- **Android files**: mini explorer for internal storage (`~/.local/share/waydroid/data/media/0`), open files in Fedora, install APKs directly, mount the folder in the Fedora file manager with `sudo mount --bind` (target `~/Waydroid`, configurable in Settings) and unmount.
- **Fedora → Android share**: mount a Fedora folder in Android with `sudo mount --bind` — Downloads → `/sdcard/Download`, Pictures → `Pictures`, Music → `Music`, Videos → `Movies`, Documents → `Documents` — with the list of active shares and an Unmount button.
- **Automatic update**: check `version.txt` and GitHub releases at each launch, install the new version with `install.sh`, then relaunch the application automatically (`--no-update` to avoid a loop). Manual check and update from the icon at the top of pages, Home or About. Uninstall the application from the interface (`install.sh --uninstall`).
- **Full-page changelog**: dedicated button in the header of each page, French or English content depending on the interface language.
- **Icon**: Waydroid logo with the little Freebuff character doing bodybuilding, in 48, 64, 128, 256 and 512 px.
- **Documentation**: README, install and development instructions, GitHub Actions workflow to publish releases.
