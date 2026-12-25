<p align="center">
  <img src="app/icons/256/ps5-waydroid-assistant.png" width="140" alt="Icône PS5 Fedora - Waydroid Assistant">
</p>

<h1 align="center">PS5 Fedora - Waydroid Assistant</h1>

<p align="center">
  <b>Installer et gérer Waydroid sur Fedora 45 sous GNOME : APK, correctifs, MicroG RE, ReVanced, téléchargements et fichiers Android.</b><br>
  Une interface graphique GTK4 / Libadwaita, en huit langues (français, anglais, espagnol, allemand, italien, portugais, russe et chinois), avec un terminal intégré.
</p>

<p align="center">
  <a href="https://github.com/nexgen999/PS5-Fedora_Waydroid-Assistant/releases"><img src="https://img.shields.io/badge/version-0.2.1-3C6EB4" alt="Version 0.2.1"></a>
  <img src="https://img.shields.io/badge/langues-8-3C6EB4" alt="8 langues">
  <img src="https://img.shields.io/badge/Fedora-45-51A2DA?logo=fedora&logoColor=white" alt="Fedora 45">
  <img src="https://img.shields.io/badge/GTK4-Libadwaita-4A86CF" alt="GTK4 et Libadwaita">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Waydroid-Fedora-0A8C5C" alt="Waydroid">
  <img src="https://img.shields.io/badge/licence-GPL--3.0--or--later-3C6EB4" alt="Licence GPL-3.0-or-later">
</p>

<p align="center">
  <a href="https://github.com/nexgen999/PS5-Fedora_Waydroid-Assistant"><img src="https://img.shields.io/badge/d%C3%A9p%C3%B4t-GitHub-181717?logo=github" alt="Dépôt GitHub"></a>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/changelog-fran%C3%A7ais-3C6EB4" alt="Changelog français"></a>
  <a href="CHANGELOG.en.md"><img src="https://img.shields.io/badge/changelog-English-3C6EB4" alt="Changelog English"></a>
  <a href="instruction.md"><img src="https://img.shields.io/badge/instructions-lire-555555" alt="Instructions"></a>
</p>

---

## Présentation

**PS5 Fedora - Waydroid Assistant** est l'outil tout-en-un pour Waydroid sur Fedora 45.
Elle reprend le style graphique des autres applications PS5 Fedora (accueil avec bandeau,
tuiles d'accès rapide, pastilles d'état, terminal à droite) et pilote les vrais outils
Fedora : `dnf`, `waydroid`, `systemctl`, `iptables`, `wm`, `mount`.

Chaque bouton affiche la commande exacte qu'il lance (par exemple
`sudo dnf install -y waydroid`) et sa sortie s'affiche dans le terminal, à droite.
Les actions qui demandent les droits root passent par `pkexec` (fenêtre d'autorisation GNOME).

## Fonctionnalités

### Accueil

- Bandeau : icône, nom, version, pastilles **Waydroid installé**, **Service actif**, **Session en cours**.
- Tuiles d'accès rapide : Waydroid, Applications (APK), Correctifs & réglages, MicroG & ReVanced, Téléchargements, Fichiers Android.
- État Waydroid : paquet (version `rpm`), service `waydroid-container.service`, session, image Android.
- Mises à jour de l'application : version installée, version disponible, **Vérifier**, **Mettre à jour**, changelog, dépôt GitHub.
- Activité récente : les dernières actions réussies.

### En-tête de chaque page

- **Icône de mise à jour** (`view-refresh-symbolic`) : devient colorée quand une version est disponible ; un clic installe la mise à jour (ou vérifie).
- **Pastille de version** (`v0.1.0`).
- **Bouton changelog** : ouvre le journal des versions en pleine page.
- Bouton du terminal (panneau de droite repliable) et bouton Actualiser.

### Waydroid

- **Installer Waydroid en un clic** : `sudo dnf install -y waydroid`.
- **Désinstaller Waydroid** : `sudo dnf remove -y waydroid` (avec confirmation).
- **Service** : boutons **Démarrer**, **Arrêter**, **Redémarrer** le service `waydroid-container.service` pour économiser des ressources quand Android ne sert pas.
- **Conteneur Android** (options avancées de la documentation) : `sudo waydroid container start|stop|restart|freeze|unfreeze`. **Geler** suspend le conteneur sans fermer les applications ; **Dégeler** le remet en marche.
- **Image Android** : choix `VANILLA`, `FOSS` ou `GAPPS` et de la rom (`LineageOS` ou `Bliss` avec `-r`), initialisation avec les adresses OTA officielles (`-c https://ota.waydro.id/system -v https://ota.waydro.id/vendor -r lineage -s …`), mise à jour (`sudo waydroid upgrade`) et réinitialisation complète (données effacées, avec confirmation).
- **Certification Google Play (GAPPS)** : bouton **Obtenir l'identifiant Android** (`sudo waydroid shell -- sh -c "sqlite3 /data/data/*/*/gservices.db 'select value from main where name = \"android_id\";'"`), puis lien vers `https://www.google.com/android/uncertified` ; il reste à arrêter la session Waydroid et relancer Android.
- **Diagnostics** : `waydroid log -n 200` (suivre le journal), `waydroid log -c` (vider), `sudo waydroid logcat`, `systemctl status waydroid-container --no-pager`, vérification du noyau (`grep -i -e android -e memfd -e ashmem /boot/config-$(uname -r)`), `ip addr show`, et lien vers le dépôt de bugs Waydroid.
- **Lancer** : `waydroid show-full-ui`, `waydroid session start` (la commande reste active pendant la session) et `waydroid session stop`.

### Applications (APK)

- **Installer un APK** depuis un fichier (sélecteur `*.apk`) avec `waydroid app install`.
- Liste des applications installées dans Waydroid (`waydroid app list`) : **Lancer** (`waydroid app launch <paquet>`) et **Désinstaller** (`waydroid app remove <paquet>`, avec confirmation).
- Raccourci vers le dossier des téléchargements.

### Correctifs & réglages

| Catégorie | Ce que fait l'application |
| --- | --- |
| **Réseau** | `sudo iptables -P FORWARD ACCEPT`, affichage des règles FORWARD, `sudo sysctl -w net.ipv4.ip_forward=1`, version permanente via `/etc/sysctl.d/99-waydroid.conf`, et firewalld : `sudo firewall-cmd --zone=trusted --add-interface=waydroid0 --permanent && sudo firewall-cmd --reload`. |
| **Fenêtres** | Active le mode multi-fenêtres : `waydroid prop set persist.waydroid.multi_windows true` puis `waydroid session stop` et `sudo systemctl restart waydroid-container`. Bouton **Réinitialiser** pour remettre la valeur d'origine (`false`). |
| **Résolution** | Préréglages (1920×1080, 1600×900, 1280×720, 2560×1440, 2560×1600, 1024×768, portrait 1080×1920, 720×1280) ou valeurs personnalisées : `persist.waydroid.width`, `persist.waydroid.height`, marges à 0, `waydroid session stop`, redémarrage du service. |
| **DPI** | Préréglages 160, 200, 213 (d'origine), 240, 280, 320, 420 ou valeur personnalisée avec `sudo waydroid shell -- wm density <DPI>` ; bouton **DPI d'origine** (`wm density reset`). |
| **Affichage d'origine** | `sudo waydroid shell -- wm size reset`, `sudo waydroid shell -- wm density reset`, `waydroid prop set persist.waydroid.width ""`, `…height ""`, marges effacées, puis `waydroid session stop` et `sudo systemctl restart waydroid-container`. |
| **Mode tablette / téléphone** | Préréglages **Mode tablette** (1920 × 1080, DPI 160) et **Mode téléphone** (540 × 960, DPI 240) : `persist.waydroid.width` / `height`, `waydroid session stop`, `sudo systemctl restart waydroid-container`, puis `sudo waydroid shell -- wm density <DPI>`. **Bloquer la rotation** : `sudo waydroid shell -- settings put system accelerometer_rotation 0` (`1` pour réactiver). |
| **Appliquer les changements** | `waydroid session stop` puis `sudo systemctl restart waydroid-container` en un clic, après une modification de propriété. |
| **Comportement Android** | Interrupteurs pour `suspend`, `uevent`, `reverse_scrolling`, `cursor_on_subsurface`, `invert_colors`, et options de débogage `no_presentation`, `cursor_force_shm`, `no_background_subsurface`, `use_subsurface` (`waydroid prop set persist.waydroid.…`). |
| **Tactile & Wi-Fi** | `fake_touch` et `fake_wifi` (noms de paquets séparés par des virgules, jokers `*`, 91 caractères max). |
| **Marges** | `width_padding` et `height_padding` (0 à 9999). |
| **GPU & machines virtuelles** | Mode logiciel pour GPU non pris en charge (NVIDIA, VM) : ajoute `ro.hardware.gralloc=default` et `ro.hardware.egl=swiftshader` dans `[properties]` de `/var/lib/waydroid/waydroid.cfg` puis lance `sudo waydroid upgrade -o`. **Revenir à l'accélération GPU** retire ces deux lignes et recharge la configuration. |

### MicroG & ReVanced

- **MicroG RE** (https://github.com/MorpheApp/MicroG-RE) : bouton **Installer MicroG RE (un clic)** — télécharge l'APK universel de la dernière release, puis lance `waydroid app install` automatiquement. Les autres variantes sont listées (universelle sans icône, ARM64, ARMv7).
- **ReVanced / ReVanced Extended non-root** (https://github.com/FiorenMas/Revanced-And-Revanced-Extended-Non-Root) : lecture de la release `all`, filtrage des APK **universels, x86_64 et x86** (compatibles Waydroid sur PC), les variantes ARM des téléphones sont écartées. Recherche, téléchargement ou **télécharger et installer** pour chaque variante. YouTube, YouTube Music et Google Photos signalent qu'ils nécessitent MicroG RE.
- Les listes viennent de l'API GitHub et sont mises en cache 30 minutes dans `~/.cache/ps5-waydroid-assistant/catalog.json`.

### Téléchargements

- Gestionnaire local : file d'attente, **barre de progression** par fichier (et barre globale en haut de la fenêtre), annulation, réessai, suppression, « Supprimer les téléchargements terminés ».
- Dossier : `~/.local/share/ps5-waydroid-assistant/downloads` (index `~/.local/share/ps5-waydroid-assistant/downloads.json`). Les fichiers portent l'extension `.apk` et restent installables plus tard.
- Bouton **Installer** sur chaque APK téléchargé : installation directe dans Waydroid.

### Fichiers Android

- Mini explorateur du stockage interne : `~/.local/share/waydroid/data/media/0` (dossiers, fichiers, tailles, dossier parent, actualiser).
- Ouvre un fichier dans son application Fedora par défaut, affiche le dossier dans Fichiers, et propose **Installer** pour les APK.
- **Monter dans l'explorateur Fedora** : `sudo bindfs --mirror=$(id -u) <stockage Android> ~/Waydroid` (dossier cible modifiable dans Réglages ; `bindfs` est installé par DNF s'il manque, avec repli sur `mount --bind`). Le dossier monté appartient à ton compte : **Ouvrir le dossier monté** l'ouvre dans Fichiers sans mot de passe, même quand le stockage Android appartient à root. Bouton **Démonter** (`sudo umount ~/Waydroid`). Le montage dure jusqu'au prochain redémarrage.
- **Partage Fedora → Android** : choisir un dossier (Téléchargements, Images, Musique, Vidéos, Documents) puis **Partager** : `sudo mount --bind ~/Downloads ~/.local/share/waydroid/data/media/0/Download` (même principe pour `Pictures`, `Music`, `Movies`, `Documents`). Les partages actifs sont listés avec un bouton **Démonter** ; ils disparaissent au redémarrage.

### Réglages

Thème (Suivre GNOME, Clair, Sombre), couleur d'accentuation, animations, densité, langue (Français, English, Español, Deutsch, Italiano, Português, Русский, 简体中文), terminal ouvert au lancement, vérification au lancement, installation automatique des mises à jour, dossier de montage.

Au premier lancement, une fenêtre bilingue français / anglais propose de choisir la langue de l'application. Le choix est enregistré et la fenêtre ne revient plus.

### À propos

Version, licence GPL-3.0-or-later, liens (dépôt GitHub, changelog, MicroG RE, ReVanced non-root), maintenance (vérifier, mettre à jour, désinstaller l'application).

## Mise à jour automatique

1. À chaque lancement (option `check_updates`), l'application lit `app/version.txt` sur `main` (fichier brut + API GitHub) et la dernière release dont le tag ressemble à une version (`v0.1.0`).
2. Si une version est plus récente et que `auto_update` est activé : téléchargement de l'archive de release (ou de `main`), extraction, exécution de `app/install.sh --source …` via `pkexec` dans `/opt/ps5-waydroid-assistant`.
3. Une fois l'installation terminée, l'application se ferme et se **relance automatiquement** avec `--no-update` pour éviter une boucle. Sans `--no-update` (lancement normal), la vérification a lieu à nouveau.

L'icône de mise à jour en haut des pages lance aussi la vérification ou l'installation : un clic quand une version est disponible l'installe directement, puis l'application se relance toute seule dès la fin de l'installation. La désinstallation de l'application se fait depuis l'interface (`install.sh --uninstall`).

## Installation

Prérequis : Fedora 45 (GNOME, Wayland), `python3-gobject`, `gtk4`, `libadwaita`, `polkit`.

```bash
git clone https://github.com/nexgen999/PS5-Fedora_Waydroid-Assistant.git
cd PS5-Fedora_Waydroid-Assistant
sudo ./app/install.sh
```

En une seule ligne :

```bash
git clone https://github.com/nexgen999/PS5-Fedora_Waydroid-Assistant.git && cd PS5-Fedora_Waydroid-Assistant && sudo ./app/install.sh
```

Pour désinstaller l'application :

```bash
sudo /opt/ps5-waydroid-assistant/app/install.sh --uninstall
```

L'application est installée dans `/opt/ps5-waydroid-assistant`, avec le lanceur
`/usr/local/bin/ps5-waydroid-assistant`, l'entrée de menu
`io.github.nexgen999.WaydroidAssistant.desktop` (même nom que l'identifiant de l'application,
pour l'icône dans le dock et le menu) et les icônes hicolor.
Le script installe les dépendances manquantes avec `dnf`.

```bash
ps5-waydroid-assistant                 # lancer l'application
ps5-waydroid-assistant --page tweaks   # ouvrir directement une page
ps5-waydroid-assistant --version       # afficher la version
sudo /opt/ps5-waydroid-assistant/app/install.sh --uninstall
```

Voir [instruction.md](instruction.md) pour les instructions détaillées (développement,
publication d'une release, ajout d'une langue, dépannage).

## Ligne de commande utile

| Action | Commande |
| --- | --- |
| Installer Waydroid | `sudo dnf install -y waydroid` |
| Désinstaller Waydroid | `sudo dnf remove -y waydroid` |
| Service | `sudo systemctl start\|stop\|restart waydroid-container.service` |
| Conteneur (geler / dégeler) | `sudo waydroid container freeze` · `sudo waydroid container unfreeze` · `start\|stop\|restart` |
| Initialiser l'image | `sudo waydroid init -c https://ota.waydro.id/system -v https://ota.waydro.id/vendor -r lineage -s GAPPS` |
| Mode logiciel GPU | `ro.hardware.gralloc=default` + `ro.hardware.egl=swiftshader` dans `/var/lib/waydroid/waydroid.cfg`, puis `sudo waydroid upgrade -o` |
| Journal / logcat | `waydroid log -n 200` · `waydroid log -c` · `sudo waydroid logcat` |
| Certification Google Play | `sudo waydroid shell -- sh -c "sqlite3 /data/data/*/*/gservices.db 'select value from main where name = \"android_id\";'"` |
| Firewalld | `sudo firewall-cmd --zone=trusted --add-interface=waydroid0 --permanent && sudo firewall-cmd --reload` |
| Partage Fedora → Android | `sudo mount --bind ~/Downloads ~/.local/share/waydroid/data/media/0/Download` |
| Installer un APK | `waydroid app install fichier.apk` |
| Lister / lancer / supprimer | `waydroid app list` · `waydroid app launch <paquet>` · `waydroid app remove <paquet>` |
| Correctif réseau | `sudo iptables -P FORWARD ACCEPT` |
| Multi-fenêtres | `waydroid prop set persist.waydroid.multi_windows true` puis `sudo systemctl restart waydroid-container` |
| Résolution | `waydroid prop set persist.waydroid.width 1920` et `…height 1080` |
| DPI | `sudo waydroid shell -- wm density 240` |
| Remise à zéro affichage | `sudo waydroid shell -- wm size reset` · `sudo waydroid shell -- wm density reset` · `waydroid prop set persist.waydroid.width ""` · `…height ""` |
| Monter les fichiers Android | `sudo bindfs --mirror=$(id -u) ~/.local/share/waydroid/data/media/0 ~/Waydroid` (repli : `sudo mount --bind`) |

## Développement

```bash
python3 -m py_compile app/waydroid_assistant/*.py app/waydroid_assistant/pages/*.py
python3 app/ps5-waydroid-assistant --page home
```

Structure du projet :

```
app/
  ps5-waydroid-assistant          lanceur
  ps5-waydroid-assistant.desktop  entrée de menu
  install.sh                      installation / désinstallation
  version.txt                     version publiée (lue par l'auto-update)
  icons/                          icône (16 → 512 px) + PNG 512
  langs/                          fr, en, es, de, it, pt, ru, zh (.json)
  waydroid_assistant/
    app.py, window.py             application et fenêtre principale
    theme.py, terminal.py, runner.py, i18n.py, paths.py, net.py
    waydroid.py                   commandes et analyse Waydroid (sans GTK)
    catalog.py                    MicroG RE et ReVanced (sans GTK)
    downloads.py                  gestionnaire de téléchargements
    updater.py, changelog.py
    pages/                        home, install, apps, tweaks, catalog,
                                  downloads, files, settings, about, changelog
CHANGELOG.md / CHANGELOG.en.md
instruction.md
.github/workflows/release.yml
```

## Langues

L'application est traduite en huit langues : français (`fr.json`), anglais (`en.json`),
espagnol (`es.json`), allemand (`de.json`), italien (`it.json`), portugais (`pt.json`),
russe (`ru.json`) et chinois simplifié (`zh.json`). Les clés absentes retombent sur l'anglais
puis sur la clé brute.

Au premier lancement, une fenêtre bilingue français / anglais propose de choisir la langue. Le choix est ensuite
modifiable dans **Réglages → Langue**. Tous les textes de l'interface suivent la langue choisie,
y compris les messages du terminal et des mises à jour.

Pour ajouter une langue : copier `app/langs/en.json` vers `app/langs/<code>.json`,
traduire les valeurs, puis ajouter le code dans `LANG_NAMES` (`app/waydroid_assistant/i18n.py`).

## Crédits

- Auteur : nexgen999.
- [MicroG RE](https://github.com/MorpheApp/MicroG-RE) par MorpheApp.
- [ReVanced / ReVanced Extended non-root](https://github.com/FiorenMas/Revanced-And-Revanced-Extended-Non-Root) par FiorenMas.
- [Waydroid](https://waydro.id) et son logo ; personnage Freebuff pour l'icône.

## Licence

GPL-3.0-or-later.
