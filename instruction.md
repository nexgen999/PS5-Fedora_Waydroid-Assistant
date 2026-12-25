# Instructions — PS5 Fedora - Waydroid Assistant

Ce fichier explique comment installer, utiliser, développer et publier l'application.

## 1. Ce que fait l'application

PS5 Fedora - Waydroid Assistant est une application GTK4 / Libadwaita (Python 3) pour
Fedora 45 sous GNOME. Elle sert d'assistant Waydroid :

- installer ou désinstaller Waydroid avec DNF en un clic ;
- piloter le service `waydroid-container.service` (démarrer, arrêter, redémarrer) ;
- initialiser, mettre à jour ou réinitialiser l'image Android (`VANILLA`, `FOSS`, `GAPPS`) ;
- installer un APK, lancer ou désinstaller une application Android ;
- appliquer les correctifs : réseau (`iptables -P FORWARD ACCEPT`), multi-fenêtres,
  résolution, DPI, remise à zéro de l'affichage, propriétés Android (`persist.waydroid.*`) ;
- installer MicroG RE en un clic et télécharger / installer les applications
  ReVanced non-root compatibles Waydroid (universelles, x86_64, x86) ;
- gérer les téléchargements locaux d'APK avec barres de progression ;
- explorer les fichiers Android et monter le stockage dans l'explorateur Fedora ;
- se mettre à jour toute seule depuis le dépôt GitHub et se relancer automatiquement ;
- se désinstaller depuis l'interface ;
- proposer le choix de la langue au premier lancement (fenêtre bilingue français / anglais ;
  8 langues : français, anglais, espagnol, allemand, italien, portugais, russe, chinois simplifié) ;
- afficher le changelog en pleine page, en français ou en anglais.

## 2. Installation

### Prérequis

- Fedora 45 Workstation (GNOME, Wayland).
- `python3-gobject`, `gtk4`, `libadwaita`, `polkit` (installés automatiquement par le script si besoin).
- `dnf`, `systemctl`, `waydroid` (installé par l'application), `iptables`, `mount`.

### Depuis le dépôt

```bash
git clone https://github.com/nexgen999/PS5-Fedora_Waydroid-Assistant.git
cd PS5-Fedora_Waydroid-Assistant
sudo ./app/install.sh
```

Le script copie l'application dans `/opt/ps5-waydroid-assistant/app`, crée le lien
`/usr/local/bin/ps5-waydroid-assistant`, l'entrée de menu
`/usr/share/applications/ps5-waydroid-assistant.desktop` et les icônes dans
`/usr/share/icons/hicolor/*/apps/` et `/usr/share/pixmaps/`.

### Options du script

```bash
sudo ./app/install.sh                  # installer
sudo ./app/install.sh --uninstall      # désinstaller l'application
./app/install.sh --source app --help   # aide
```

Variables utiles (tests / installation sans root dans un dossier choisi) :
`PS5WA_PREFIX`, `PS5WA_BIN`, `PS5WA_DESKTOP`, `PS5WA_ICON`, `PS5WA_ICON_ROOT`, `PS5WA_SKIP_DEPS`.

### Désinstallation

Depuis l'application : **À propos → Désinstaller Waydroid Assistant**. En ligne de commande :

```bash
sudo /opt/ps5-waydroid-assistant/app/install.sh --uninstall
```

La désinstallation de l'application ne supprime ni Waydroid, ni ses données Android, ni
les téléchargements, ni les réglages (`~/.config/ps5-waydroid-assistant`).

## 3. Utilisation pas à pas

### 3.1 Installer Waydroid

1. Ouvrir la page **Waydroid**.
2. Cliquer sur **Installer** : `sudo dnf install -y waydroid` est lancé (autorisation polkit).
3. Choisir le type d'image (**VANILLA**, **FOSS** ou **GAPPS**) et la rom (LineageOS ou
   Bliss) puis cliquer sur **Initialiser**.
   La commande lancée est :
   `sudo waydroid init -c https://ota.waydro.id/system -v https://ota.waydro.id/vendor -r lineage -s <TYPE>`.
4. Cliquer sur **Lancer** (`waydroid show-full-ui`).

La page affiche l'état du paquet, du service et de la session.

### 3.2 Économiser des ressources

Dans **Waydroid → Service du conteneur** : boutons **Démarrer**, **Arrêter**, **Redémarrer**
(`systemctl start|stop|restart waydroid-container.service`). **Arrêter la session** lance
`waydroid session stop`. **Démarrer la session Waydroid** lance `waydroid session start`
(la commande reste active pendant la session).

Dans **Waydroid → Conteneur Android** (options avancées, documentation Waydroid) :
`sudo waydroid container start|stop|restart|freeze|unfreeze`. **Geler** suspend le
conteneur sans fermer les applications ; **Dégeler** le remet en marche.

### 3.3 Installer / désinstaller un APK

- Page **Applications (APK)** → **Choisir un APK…** : `waydroid app install <fichier>`.
- Chaque application listée par `waydroid app list` a un bouton **Lancer**
  (`waydroid app launch <paquet>`) et **Désinstaller** (`waydroid app remove <paquet>`).
- Waydroid doit tourner (service actif, et Android lancé au moins une fois) pour lister
  ou installer des applications.

### 3.4 Correctif réseau

Page **Correctifs & réglages → Réseau** :

- **Appliquer** : `sudo iptables -P FORWARD ACCEPT`.
- **Afficher les règles FORWARD** : `iptables --list-rules | grep -i forward`.
- **Activer le routage IPv4** : `sudo sysctl -w net.ipv4.ip_forward=1`.
- **Garder le routage IPv4** : écrit `/etc/sysctl.d/99-waydroid.conf`
  (`net.ipv4.ip_forward = 1`) puis `sudo sysctl --system`.

La politique `iptables` n'est pas conservée après un redémarrage : relancer le correctif
après chaque démarrage, ou utiliser la ligne firewalld ci-dessous.

- **Firewalld** : `sudo firewall-cmd --zone=trusted --add-interface=waydroid0 --permanent`
  puis `sudo firewall-cmd --reload` (bouton **Appliquer** dans la page Réseau).

### 3.5 Fenêtres redimensionnables (multi-fenêtres)

Page **Correctifs & réglages → Fenêtres** :

- **Activer** : `waydroid prop set persist.waydroid.multi_windows true` puis
  `sudo systemctl restart waydroid-container`.
- **Réinitialiser** : remet `persist.waydroid.multi_windows` à `false` puis redémarre le
  service (valeur d'origine).

### 3.6 Résolution et DPI

Page **Correctifs & réglages → Résolution & DPI** :

- **Résolution** : choisir un préréglage ou saisir largeur × hauteur, puis appliquer.
  Commandes : `waydroid prop set persist.waydroid.width <L>`,
  `waydroid prop set persist.waydroid.height <H>`,
  `waydroid prop set persist.waydroid.width_padding 0`,
  `waydroid prop set persist.waydroid.height_padding 0`,
  `sudo systemctl restart waydroid-container`.
- **DPI** : préréglage ou valeur (72 à 640) :
  `sudo waydroid shell -- wm density <DPI>` (213 = valeur d'origine).
- **Remettre l'affichage d'origine** :
  `sudo waydroid shell -- wm size reset`,
  `sudo waydroid shell -- wm density reset`,
  `waydroid prop set persist.waydroid.width ""`,
  `waydroid prop set persist.waydroid.height ""`,
  `waydroid prop set persist.waydroid.width_padding ""`,
  `waydroid prop set persist.waydroid.height_padding ""`,
  `sudo systemctl restart waydroid-container`.

La résolution demande un redémarrage de Waydroid (fait automatiquement) ; le DPI
s'applique pendant qu'Android tourne. Le bouton **DPI d'origine** lance
`sudo waydroid shell -- wm density reset`.

- **Mode tablette / téléphone** (groupe dédié) : **Mode tablette** (1920 × 1080, DPI 160)
  et **Mode téléphone** (540 × 960, DPI 240) enchaînent
  `waydroid prop set persist.waydroid.width <L>`,
  `waydroid prop set persist.waydroid.height <H>`,
  `waydroid session stop`, `sudo systemctl restart waydroid-container`, puis
  `sudo waydroid shell -- wm density <DPI>`.
- **Rotation automatique** : **Bloquer la rotation** lance
  `waydroid prop set persist.waydroid.invert_colors false` puis
  `sudo waydroid shell -- settings put system accelerometer_rotation 0` ;
  **Réactiver la rotation** remet `accelerometer_rotation` à `1`. Les deux enchaînent
  `waydroid session stop` et `sudo systemctl restart waydroid-container`.
- **Appliquer les changements** : groupe en bas de page avec le bouton qui lance
  `waydroid session stop` puis `sudo systemctl restart waydroid-container`. À utiliser
  après avoir modifié une propriété avec un interrupteur ou un champ.

Rappel affiché en haut de la page : pour que les commandes `waydroid prop set` soient
enregistrées, la session Waydroid doit être démarrée (`waydroid session start`, bouton
**Démarrer la session Waydroid** dans la page Waydroid). La commande `waydroid session
start` reste active pendant la session : utilise **Arrêter la session** ou **Arrêter la
 tâche** dans le terminal pour la fermer.

### 3.7 Autres propriétés Android

- **Comportement** : `suspend`, `uevent`, `reverse_scrolling`, `cursor_on_subsurface`,
  `invert_colors`, et options de débogage `no_presentation`, `cursor_force_shm`,
  `no_background_subsurface`, `use_subsurface` (interrupteur + bouton Réinitialiser).
- **Tactile & Wi-Fi** : `fake_touch` et `fake_wifi` (ex. `com.rovio.*`, 91 caractères max).
- **Marges** : `width_padding`, `height_padding` (0 à 9999).
- **GPU & machines virtuelles** (page **GPU & machines virtuelles**) : si l'écran est noir,
  brouillé ou plante (NVIDIA, VM), **Mode logiciel (SwiftShader)** ajoute
  `ro.hardware.gralloc=default` et `ro.hardware.egl=swiftshader` dans la section
  `[properties]` de `/var/lib/waydroid/waydroid.cfg`, puis lance `sudo waydroid upgrade -o`.
  **Revenir à l'accélération GPU** retire ces lignes et relance `sudo waydroid upgrade -o`.
- **Certification Google Play (GAPPS)** (page Waydroid) : **Obtenir l'identifiant Android**
  lance `sudo waydroid shell -- sh -c "sqlite3 /data/data/*/*/gservices.db 'select value from main where name = \"android_id\";'"` ;
  noter le numéro, l'enregistrer sur `https://www.google.com/android/uncertified`,
  attendre quelques minutes, puis arrêter la session Waydroid et relancer Android.
- **Diagnostics** (page Waydroid) : **Afficher** le journal (`waydroid log -n 200`),
  **Vider** le journal (`waydroid log -c`), **Logcat Android** (`sudo waydroid logcat`),
  **État du service** (`systemctl status waydroid-container --no-pager -l`),
  **Vérifier le noyau** (`grep -i -e android -e memfd -e ashmem /boot/config-$(uname -r)`),
  **Interfaces réseau** (`ip addr show`).

### 3.8 MicroG RE et ReVanced

Page **MicroG & ReVanced** :

1. **Installer MicroG RE (un clic)** : prend l'APK universel de la dernière release
   MorpheApp/MicroG-RE, le télécharge dans le gestionnaire local, puis lance
   `waydroid app install` automatiquement dès la fin du téléchargement.
2. Applications ReVanced / ReVanced Extended : seules les variantes **universelles,
   x86_64 et x86** sont listées. Deux boutons par variante :
   - télécharger seulement ;
   - télécharger et installer automatiquement.
3. YouTube, YouTube Music, YouTube Lite et Google Photos affichent « nécessite MicroG RE ».

Le catalogue est mis en cache 30 minutes (`~/.cache/ps5-waydroid-assistant/catalog.json`).
La limite d'API GitHub sans jeton est de 60 requêtes par heure ; le cache évite de la
consommer trop vite. Le bouton Actualiser de la page recharge depuis le cache ou le réseau.

### 3.9 Téléchargements

Page **Téléchargements** :

- dossier local : `~/.local/share/ps5-waydroid-assistant/downloads` ;
- barres de progression par fichier + barre globale en haut de la fenêtre ;
- boutons Annuler, Réessayer, Supprimer, « Supprimer les téléchargements terminés » ;
- bouton **Installer** sur chaque APK téléchargé ;
- les bouts de fichier `.part` ne sont jamais laissés en fichier `.apk` incomplet.

### 3.10 Fichiers Android

Page **Fichiers Android** :

- mini explorateur de `~/.local/share/waydroid/data/media/0` : dossiers, fichiers, dossier
  parent, actualiser ; un clic sur un fichier l'ouvre avec l'application Fedora par défaut ;
- un APK peut être installé directement depuis la liste ;
- **Monter dans le gestionnaire de fichiers Fedora** :
  `sudo mkdir -p ~/Waydroid && sudo mount --bind ~/.local/share/waydroid/data/media/0 ~/Waydroid`
  puis **Ouvrir le dossier monté** (Nautilus) ; **Démonter** lance `sudo umount ~/Waydroid`.
  Le dossier cible se règle dans **Réglages → Dossier de montage** (`~/Waydroid` par défaut).
  Le montage disparaît au redémarrage.
- **Partage Fedora → Android** : choisir un dossier dans la liste (Téléchargements →
  `/sdcard/Download`, Images → `Pictures`, Musique → `Music`, Vidéos → `Movies`,
  Documents → `Documents`) puis **Partager** :
  `sudo mount --bind ~/Downloads ~/.local/share/waydroid/data/media/0/Download`.
  Les partages actifs sont listés avec un bouton **Démonter** (`sudo umount <cible>`).
  Démonter le partage avant le stockage Android, sinon `umount` échoue (dossier occupé).
  Les partages disparaissent au redémarrage.

## 4. Mise à jour automatique et relance

À chaque lancement (si `Vérifier au lancement` est activé) :

1. `updater.check()` lit `app/version.txt` sur `main` (via `raw.githubusercontent.com` et
   l'API GitHub) et le dernier tag de release (`vX.Y.Z`).
2. Si la version publiée est plus récente que `app/version.txt` installé et que
   `Installer les mises à jour automatiquement` est activé :
   - téléchargement de l'archive `.tar.gz` de la release (ou de `main` si aucune release) ;
   - extraction dans un dossier temporaire ;
   - `pkexec bash app/install.sh --source <dossier>` : remplace `/opt/ps5-waydroid-assistant` ;
   - relance automatique : le lanceur installé est démarré avec `--no-update` puis
     l'ancienne fenêtre se ferme.
3. `--no-update` empêche une seconde vérification au redémarrage (pas de boucle).

L'icône de mise à jour en haut de chaque page :

- icône normale = vérifier (bouton manuel) ;
- icône colorée = une mise à jour est disponible ; un clic propose de l'installer.

Réglages concernés : **Vérifier au lancement** et **Installer les mises à jour automatiquement**.

## 5. Publier une version (pour que l'auto-update fonctionne)

1. Modifier `app/version.txt` (ex. `0.1.1`).
2. Ajouter l'entrée en tête de `CHANGELOG.md` et `CHANGELOG.en.md`.
3. Commit et push sur `main`.
4. Créer le tag et le pousser :

```bash
git tag v0.1.1
git push origin main --tags
```

Le workflow `.github/workflows/release.yml` construit alors
`dist/ps5-waydroid-assistant-0.1.1.tar.gz` (dossier `app/` uniquement) et crée la release
GitHub. L'auto-update télécharge cette archive ; sans release, elle prend l'archive de
`main` dès que `app/version.txt` sur `main` est plus récent.

## 6. Développement

### Lancer depuis le dépôt (sans installer)

```bash
python3 app/ps5-waydroid-assistant --page home
python3 -m waydroid_assistant --version      # depuis app/ : PYTHONPATH=app
```

### Vérifications

```bash
python3 -m py_compile app/waydroid_assistant/*.py app/waydroid_assistant/pages/*.py
```

Modules sans dépendance GTK (testables seuls sous Python) : `paths.py`, `i18n.py`,
`waydroid.py`, `catalog.py`, `downloads.py`, `changelog.py`, `updater.py`, `net.py`.

### Variables d'environnement

| Variable | Effet |
| --- | --- |
| `PS5WA_PAGE` | page ouverte au lancement (`home`, `install`, `apps`, `tweaks`, `catalog`, `downloads`, `files`, `settings`, `about`) |
| `PS5WA_ELEVATE` | remplace le préfixe d'élévation (`pkexec` / `sudo`) — utile pour les tests |
| `PS5WA_ANDROID_ROOT` | remplace `~/.local/share/waydroid/data/media/0` |
| `PS5WA_APP_DIR` | dossier où chercher le paquet `waydroid_assistant` |

Fichiers utilisateur :

| Chemin | Contenu |
| --- | --- |
| `~/.config/ps5-waydroid-assistant/config.json` | réglages |
| `~/.config/ps5-waydroid-assistant/activity.json` | activité récente |
| `~/.local/share/ps5-waydroid-assistant/downloads/` | APK téléchargés |
| `~/.local/share/ps5-waydroid-assistant/downloads.json` | index des téléchargements |
| `~/.cache/ps5-waydroid-assistant/catalog.json` | cache catalogue (30 min) |
| `~/.local/state/ps5-waydroid-assistant/launch.log` | traces d'erreur au lancement |

### Ajouter une langue

1. Copier `app/langs/en.json` vers `app/langs/<code>.json` et traduire les valeurs.
2. Ajouter `<code>: "<Nom>"` dans `LANG_NAMES` (`app/waydroid_assistant/i18n.py`).
3. La nouvelle langue apparaît dans **Réglages → Langue** et dans la fenêtre de choix
   du premier lancement. Les clés absentes retombent sur l'anglais. Les messages du
   terminal et des mises à jour passent aussi par les fichiers de langue (`run.*`,
   `updater.*`, `size.*`, `net.*`).
4. Pour le changelog : créer `CHANGELOG.<code>.md` (sinon l'anglais est utilisé).

Pour re-proposer le choix de la langue au prochain lancement, mettre `"language_chosen": false`
dans `~/.config/ps5-waydroid-assistant/config.json`.

### Ajouter une commande ou une propriété

- Commandes Waydroid : ajouter la fonction dans `app/waydroid_assistant/waydroid.py`
  (liste d'arguments, jamais de shell inutile), puis une ligne dans la page concernée.
- Propriété booléenne / texte / entier : ajouter un `Prop(...)` dans `BOOL_PROPS`,
  `STRING_PROPS` ou `INT_PROPS` (`waydroid.py`), avec les clés `prop.*` dans les deux
  fichiers de langue. La page Correctifs & réglages crée la ligne automatiquement.
- Nouvelle page : créer `app/waydroid_assistant/pages/<nom>.py` avec `build(window)`,
  l'inscrire dans `sections.py` et dans `builders` de `window.py`, ajouter les traductions.

## 7. Dépannage

- **« Autorisation refusée ou annulée (polkit) »** : la fenêtre d'autorisation GNOME a été
  fermée ou refusée ; relancer l'action.
- **Waydroid ne démarre pas** : vérifier `sudo systemctl status waydroid-container.service`
  dans le terminal intégré ; vérifier que le noyau Fedora fournit `binder` avec le bouton
  **Vérifier le noyau** de la page Waydroid. Le journal complet est dans **Journal Waydroid**.
- **Couleurs fausses ou écran noir (NVIDIA, VM)** : appliquer **Mode logiciel (SwiftShader)**
  dans **Correctifs & réglages → GPU & machines virtuelles**.
- **Pas d'Internet dans Android** : appliquer le correctif réseau puis vérifier
  `iptables --list-rules | grep -i forward` → `-P FORWARD ACCEPT`.
- **Waydroid reste en plein écran** : activer le mode multi-fenêtres dans
  **Correctifs & réglages → Fenêtres**, puis relancer Android.
- **Image Android noire / non initialisée** : initialiser l'image avec les adresses OTA
  (déjà fournies par l'application) ; sur Fedora, le paquet ne les configure pas seul.
- **APK impossible à installer** : démarrer le service Waydroid et lancer Android
  (`show-full-ui`) au moins une fois, puis réessayer.
- **« Impossible de joindre le dépôt »** : vérifier la connexion réseau ; l'API GitHub
  non authentifiée est limitée à 60 requêtes par heure (le cache de 30 minutes aide).
- **La mise à jour ne se déclenche pas** : vérifier que `app/version.txt` sur `main` ou le
  tag de release est supérieur à la version installée ; la vérification au lancement peut
  être désactivée dans Réglages. La trace d'erreur éventuelle est dans
  `~/.local/state/ps5-waydroid-assistant/launch.log`.
- **Montage des fichiers Android** : le montage `mount --bind` est temporaire ; le refaire
  après un redémarrage. Si le dossier cible est déjà monté, le bouton affiche **Démonter**.
- **Thème** : en mode Clair ou Sombre, l'application ignore `GTK_THEME` pour forcer le mode ;
  en mode Suivre GNOME, elle suit le bureau.
