<p align="center">
  <img src="app/icons/128/ps5-waydroid-assistant.png" width="88" alt="Icône PS5 Fedora - Waydroid Assistant">
</p>

<h1 align="center">Journal des versions</h1>

<p align="center">
  <b>PS5 Fedora - Waydroid Assistant</b> — l'historique des versions, en français.<br>
  Version anglaise : <a href="CHANGELOG.en.md">CHANGELOG.en.md</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-0.2.1-3C6EB4" alt="Version 0.2.1">
  <img src="https://img.shields.io/badge/langues-8-3C6EB4" alt="8 langues">
  <img src="https://img.shields.io/badge/Fedora-45-51A2DA?logo=fedora&logoColor=white" alt="Fedora 45">
  <img src="https://img.shields.io/badge/GTK4-Libadwaita-4A86CF" alt="GTK4 et Libadwaita">
  <img src="https://img.shields.io/badge/licence-GPL--3.0--or--later-3C6EB4" alt="Licence GPL-3.0-or-later">
  <img src="https://img.shields.io/badge/d%C3%A9p%C3%B4t-GitHub-181717?logo=github" alt="Dépôt GitHub">
</p>

---

## 0.2.1 - 2026-12-25

### Nouveautés et corrections

- **Popup bilingue** : la fenêtre de choix de la langue au premier lancement est en français et en anglais (titre, message et bouton Continuer / Continue), car la langue n'est pas encore choisie.
- **Textes dynamiques traduits dans les 8 langues** : les messages du terminal (`run.*`), de la mise à jour (`updater.*`), du réseau (`net.*`), le bouton d'arrêt (`task.stop_requested`), les tailles de fichiers (`size.*` : o/Ko/Mo/Go, B/KB/MB/GB…) et les téléchargements interrompus (`downloads.interrupted`) passent par les fichiers de langue. L'ancien helper `_L` (français/anglais seulement) est retiré : tous les textes suivent la langue choisie.
- **Relecture des 6 nouvelles langues** : traductions corrigées et raccourcies pour l'interface (titres de sections, boutons, pastilles, titres de dialogue) en espagnol, allemand, italien, portugais, russe et chinois.

---

## 0.2.0 - 2026-12-25

### Nouveautés

- **Choix de la langue au premier lancement** : une fenêtre s'affiche et propose les huit langues disponibles. Le choix est enregistré dans `~/.config/ps5-waydroid-assistant/config.json` (clé `language_chosen`) et la fenêtre ne revient plus. La langue reste modifiable dans **Réglages → Langue**.
- **Huit langues** : français, anglais, espagnol, allemand, italien, portugais, russe et chinois simplifié (`app/langs/es.json`, `de.json`, `it.json`, `pt.json`, `ru.json`, `zh.json`). Chaque fichier contient toutes les clés de l'application. Les textes dynamiques sans entrée dédiée retombent sur l'anglais.
- **Réglages → Langue** : la liste déroulante affiche les huit langues dans leur nom d'origine.

---

## 0.1.3 - 2026-12-24

### Corrections

- **Icônes** : les fichiers s'appelaient `waydroid-assistant.png` alors que l'installation et l'application cherchent `ps5-waydroid-assistant.png`. Les icônes n'étaient donc pas installées : ni dans le menu, ni dans le dock, ni sur l'accueil, ni dans À propos. Elles sont renommées et installées dans toutes les tailles (48 à 512 px), avec l'ancien nom accepté en secours par `install.sh`.
- **Accueil** : l'icône et le titre sont centrés, avec le sous-titre et les pastilles ; l'encart gris reste retiré.
- **Barre latérale** : le bouton de terminal est retiré de l'en-tête latéral (il reste en haut à droite des pages).
- **À propos** : l'icône de l'application (112 px) est affichée au-dessus du nom.

---

## 0.1.2 - 2026-12-24

### Nouveautés et corrections

- **Accueil** : l'icône de l'application est affichée en grand sur l'accueil, sans l'encart gris autour du titre ; le titre, la version et les pastilles restent affichés.
- **Icône par défaut de l'application** : le fichier `.desktop` est installé sous le nom `io.github.nexgen999.WaydroidAssistant.desktop`, identique à l'identifiant de l'application. Le dock, le sélecteur de fenêtres et le menu des applications retrouvent donc l'icône de l'application.
- **Bouton de mise à jour en haut** : un clic sur l'icône de mise à jour installe directement la nouvelle version (plus de confirmation), puis l'application se relance toute seule dès la fin de l'installation (`--no-update` pour éviter une boucle). La mise à jour automatique au lancement fait de même.
- **Désinstallation** : l'ancien fichier `.desktop` (`ps5-waydroid-assistant.desktop`) est aussi supprimé.

---

## 0.1.1 - 2026-12-24

### Corrections

- **Fichiers Android** : le stockage interne appartient souvent à root, donc l'application le voyait « introuvable » et Fichiers demandait le mot de passe. Le montage utilise maintenant `bindfs --mirror=<uid>` (installé par DNF si besoin, repli sur `mount --bind`) pour que les fichiers Android appartiennent à l'utilisateur ; le mini explorateur et le bouton **Ouvrir dans Fichiers** passent par ce montage sans mot de passe. Un message explique la situation et propose **Monter**.
- **Icône du menu des applications** : l'entrée `.desktop` utilise le chemin absolu `/usr/local/bin/ps5-waydroid-assistant` et `TryExec`, pour se lancer même si `/usr/local/bin` n'est pas dans le PATH graphique.
- **Lancement** : retrait de la propriété `wrap` invalide de `Gtk.Box` sur l'accueil, et désactivation du balisage des textes contenant `&` (« Correctifs & réglages », « MicroG & ReVanced »).
- **Commandes et préréglages** : mode tablette / téléphone, blocage de la rotation, `waydroid session start`, arrêt de session puis redémarrage du conteneur après chaque modification, bouton **Appliquer les changements**, mode logiciel GPU, firewalld, partage Fedora → Android, diagnostics, certification Google Play (voir la version 0.1.0 pour la liste complète).

---

## 0.1.0 - 2026-12-24

### Première version

- **Application GTK4 / Libadwaita** pour Fedora 45 sous GNOME : interface en français et en anglais (fichiers `app/langs/*.json`), thème clair / sombre / système, couleur d'accentuation, densité, terminal intégré.
- **Waydroid en un clic** : installation avec `sudo dnf install -y waydroid`, désinstallation avec `sudo dnf remove -y waydroid`, état du paquet, du service et de la session.
- **Service Waydroid** : boutons Démarrer, Arrêter et Redémarrer (`sudo systemctl start|stop|restart waydroid-container.service`) pour économiser des ressources.
- **Conteneur Android** (documentation Waydroid) : `sudo waydroid container start|stop|restart|freeze|unfreeze` — geler et dégeler le conteneur sans fermer les applications.
- **Image Android** : initialisation `VANILLA`, `FOSS` ou `GAPPS` avec les adresses OTA officielles (`https://ota.waydro.id/system` et `https://ota.waydro.id/vendor`), choix de la rom avec `-r lineage|bliss`, mise à jour (`sudo waydroid upgrade`), réinitialisation complète avec confirmation.
- **Certification Google Play (GAPPS)** : lecture de l'`android_id` (`sudo waydroid shell -- sh -c "sqlite3 /data/data/*/*/gservices.db 'select value from main where name = \"android_id\";'"`), lien vers la page officielle d'enregistrement et rappel d'arrêter la session.
- **Diagnostics** : `waydroid log -n 200`, `waydroid log -c`, `sudo waydroid logcat`, `systemctl status waydroid-container --no-pager`, vérification du noyau (`binder`, `ashmem`, `memfd`), `ip addr show`, lien vers le dépôt de bugs Waydroid.
- **Applications (APK)** : installation d'un APK avec `waydroid app install`, liste des applications (`waydroid app list`), lancement (`waydroid app launch`) et désinstallation (`waydroid app remove`).
- **Correctifs & réglages** :
  - réseau : `sudo iptables -P FORWARD ACCEPT`, affichage des règles FORWARD, routage IPv4 immédiat et permanent (`/etc/sysctl.d/99-waydroid.conf`), ajout de `waydroid0` à la zone firewalld `trusted` (`firewall-cmd --zone=trusted --add-interface=waydroid0 --permanent` puis `--reload`) ;
  - fenêtres : `waydroid prop set persist.waydroid.multi_windows true|false`, puis `waydroid session stop` et `sudo systemctl restart waydroid-container` ;
  - résolution : `persist.waydroid.width`, `persist.waydroid.height` et marges, avec préréglages et valeurs personnalisées, puis arrêt de la session et redémarrage du conteneur ;
  - DPI : `sudo waydroid shell -- wm density <DPI>` avec préréglages (160 à 420), bouton **DPI d'origine** (`wm density reset`) ;
  - remise à zéro de l'affichage : `wm size reset`, `wm density reset`, suppression des propriétés `width` / `height` / marges, `waydroid session stop`, redémarrage du service ;
  - **mode tablette / téléphone** : préréglages Mode tablette (1920 × 1080, DPI 160) et Mode téléphone (540 × 960, DPI 240) qui enchaînent résolution, DPI, arrêt de la session et redémarrage ; blocage de la rotation (`sudo waydroid shell -- settings put system accelerometer_rotation 0`, `1` pour réactiver) ;
  - **appliquer les changements** : `waydroid session stop` puis `sudo systemctl restart waydroid-container` en un clic ; rappel affiché en haut de la page ;
  - **démarrer la session** : bouton `waydroid session start` dans la page Waydroid, en plus de `waydroid session stop` ;
  - comportement Android : `suspend`, `uevent`, `reverse_scrolling`, `cursor_on_subsurface`, `invert_colors` ;
  - options de débogage : `no_presentation`, `cursor_force_shm`, `no_background_subsurface`, `use_subsurface` ;
  - tactile et Wi-Fi par application : `fake_touch`, `fake_wifi` (91 caractères max) ;
  - marges : `width_padding`, `height_padding` ;
  - GPU et machines virtuelles : mode logiciel SwiftShader (`ro.hardware.gralloc=default` et `ro.hardware.egl=swiftshader` dans `[properties]` de `/var/lib/waydroid/waydroid.cfg`, puis `sudo waydroid upgrade -o`) et retour à l'accélération GPU.
- **Catalogue MicroG & ReVanced** : MicroG RE (MorpheApp) installé en un clic (APK universel, téléchargement puis installation automatique), catalogue ReVanced / ReVanced Extended non-root (FiorenMas) filtré sur les versions universelles, x86_64 et x86 compatibles Waydroid, recherche, téléchargement ou téléchargement + installation.
- **Gestionnaire de téléchargements local** : file d'attente, barres de progression, annulation, réessai, suppression, dossier `~/.local/share/ps5-waydroid-assistant/downloads`, index `downloads.json`, installation des APK téléchargés en un clic.
- **Fichiers Android** : mini explorateur du stockage interne (`~/.local/share/waydroid/data/media/0`), ouverture des fichiers dans Fedora, installation directe des APK, montage du dossier dans l'explorateur Fedora avec `sudo mount --bind` (cible `~/Waydroid` modifiable dans les réglages) et démontage.
- **Partage Fedora → Android** : montage d'un dossier Fedora dans Android avec `sudo mount --bind` — Téléchargements → `/sdcard/Download`, Images → `Pictures`, Musique → `Music`, Vidéos → `Movies`, Documents → `Documents` — avec la liste des partages actifs et bouton Démonter.
- **Mise à jour automatique** : vérification de `version.txt` et des releases GitHub à chaque lancement, installation automatique de la nouvelle version avec `install.sh`, puis relance automatique de l'application (`--no-update` pour éviter une boucle). Vérification et mise à jour manuelles depuis l'icône en haut des pages, l'accueil ou la page À propos. Désinstallation de l'application depuis l'interface (`install.sh --uninstall`).
- **Changelog en pleine page** : bouton dédié dans l'en-tête de chaque page, contenu français ou anglais selon la langue de l'interface.
- **Icône** : logo Waydroid avec le petit personnage Freebuff qui fait sa musculation, déclinée en 48, 64, 128, 256 et 512 px.
- **Documentation** : README, instructions d'installation et de développement, workflow GitHub Actions pour publier les releases.
