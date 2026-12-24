#!/usr/bin/env bash
# Installation de PS5 Fedora - Waydroid Assistant (Fedora, GTK4 / Libadwaita).
# Usage : sudo ./app/install.sh [--source DIR] [--uninstall]
# Seuls les fichiers de l'application sont copiés (pas la documentation du dépôt).
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE="$SRC"
PREFIX="${PS5WA_PREFIX:-/opt/ps5-waydroid-assistant}"
BIN="${PS5WA_BIN:-/usr/local/bin/ps5-waydroid-assistant}"
DESKTOP="${PS5WA_DESKTOP:-/usr/share/applications/io.github.nexgen999.WaydroidAssistant.desktop}"
ICON="${PS5WA_ICON:-/usr/share/pixmaps/ps5-waydroid-assistant.png}"
ICON_ROOT="${PS5WA_ICON_ROOT:-/usr/share/icons/hicolor}"
SKIP_DEPS="${PS5WA_SKIP_DEPS:-0}"
SLUG="ps5-waydroid-assistant"
SIZES="48 64 128 256 512"
MODE="install"

usage() {
    cat <<'EOF'
Usage : install.sh [options]

  --source DIR   dossier de l'application à installer (défaut : ce dossier)
  --uninstall    supprime Waydroid Assistant du système
  -h, --help     affiche cette aide
EOF
}

while [ $# -gt 0 ]; do
    case "$1" in
        --source)
            SOURCE="$(cd "$2" && pwd)"
            shift 2
            ;;
        --uninstall)
            MODE="uninstall"
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "Option inconnue : $1" >&2
            usage >&2
            exit 2
            ;;
    esac
done

# PS5WA_PREFIX et les autres variables PS5WA_* servent aux tests : elles
# permettent d'installer dans un dossier choisi sans être root.
if [ "$(id -u)" -ne 0 ] && [ -z "${PS5WA_PREFIX:-}" ]; then
    if command -v pkexec >/dev/null 2>&1; then
        exec pkexec bash "$0" "$@"
    fi
    echo "Cette installation demande les droits root : lance-la avec sudo." >&2
    exit 1
fi

# ------------------------------------------------------------------ désinstallation

if [ "$MODE" = "uninstall" ]; then
    rm -rf "$PREFIX"
    rm -f "$BIN" "$DESKTOP" "$ICON"
    # Ancien nom du fichier .desktop (avant l'alignement sur l'identifiant de l'application).
    rm -f "/usr/share/applications/${SLUG}.desktop" 2>/dev/null || true
    for size in $SIZES; do
        rm -f "$ICON_ROOT/${size}x${size}/apps/${SLUG}.png"
    done
    gtk-update-icon-cache -f -t "$ICON_ROOT" >/dev/null 2>&1 || true
    update-desktop-database "$(dirname "$DESKTOP")" >/dev/null 2>&1 || true
    echo "PS5 Fedora - Waydroid Assistant désinstallé."
    echo "Les réglages (~/.config/${SLUG}), les téléchargements et Waydroid lui-même sont conservés."
    exit 0
fi

# ------------------------------------------------------------------------ installation

if [ "$SKIP_DEPS" != "1" ] && ! python3 -c "import gi" >/dev/null 2>&1; then
    if command -v dnf >/dev/null 2>&1; then
        echo "Installation des dépendances GTK4 / Libadwaita…"
        dnf install -y python3-gobject gtk4 libadwaita polkit desktop-file-utils
    else
        echo "PyGObject manquant : installe python3-gobject, gtk4 et libadwaita." >&2
        exit 1
    fi
fi

if [ ! -f "$SOURCE/${SLUG}" ] || [ ! -d "$SOURCE/waydroid_assistant" ]; then
    echo "Source invalide : $SOURCE (dossier app/ attendu)" >&2
    exit 1
fi

# Seuls les fichiers utiles au fonctionnement sont copiés dans $PREFIX/app :
# lanceur, code (waydroid_assistant), traductions (langs), icônes et notes de version.
rm -rf "$PREFIX/app"
install -d -m 0755 "$PREFIX/app"
install -m 0755 "$SOURCE/${SLUG}" "$PREFIX/app/${SLUG}"
if [ -f "$SOURCE/install.sh" ]; then
    install -m 0755 "$SOURCE/install.sh" "$PREFIX/app/install.sh"
fi
install -m 0644 "$SOURCE/${SLUG}.desktop" "$PREFIX/app/${SLUG}.desktop"
if [ -f "$PREFIX/app/${SLUG}.desktop" ]; then
    sed -i "s|^Exec=.*|Exec=$BIN|; s|^TryExec=.*|TryExec=$BIN|" "$PREFIX/app/${SLUG}.desktop"
fi
if [ -f "$SOURCE/version.txt" ]; then
    install -m 0644 "$SOURCE/version.txt" "$PREFIX/app/version.txt"
fi
cp -a "$SOURCE/waydroid_assistant" "$PREFIX/app/waydroid_assistant"
cp -a "$SOURCE/langs" "$PREFIX/app/langs"

for size in $SIZES; do
    icon_src="$SOURCE/icons/$size/${SLUG}.png"
    # Ancien nom des fichiers d'icônes (archives plus anciennes).
    [ -f "$icon_src" ] || icon_src="$SOURCE/icons/$size/waydroid-assistant.png"
    if [ -f "$icon_src" ]; then
        install -Dm0644 "$icon_src" "$PREFIX/app/icons/$size/${SLUG}.png"
    fi
done
icon_src="$SOURCE/icons/${SLUG}.png"
[ -f "$icon_src" ] || icon_src="$SOURCE/icons/waydroid-assistant.png"
if [ -f "$icon_src" ]; then
    install -Dm0644 "$icon_src" "$PREFIX/app/icons/${SLUG}.png"
fi

# Notes de version : l'application lit app/CHANGELOG.md (ou .en.md).
REPO_ROOT="$(cd "$SOURCE/.." && pwd)"
for name in CHANGELOG.en.md CHANGELOG.md; do
    if [ -f "$REPO_ROOT/$name" ]; then
        install -m 0644 "$REPO_ROOT/$name" "$PREFIX/app/$name"
    fi
done
find "$PREFIX/app" -name "__pycache__" -type d -prune -exec rm -rf {} + 2>/dev/null || true

# ------------------------------------------------------------------ intégration système

install -d -m 0755 "$(dirname "$BIN")"
ln -sfn "$PREFIX/app/${SLUG}" "$BIN"
install -d -m 0755 "$(dirname "$DESKTOP")"
# Chemin absolu du lanceur : l'icône du menu des applications marche même si
# /usr/local/bin n'est pas dans le PATH de la session graphique.
awk -v bin="$BIN" '
    /^Exec=/ { print "Exec=" bin; next }
    /^TryExec=/ { print "TryExec=" bin; next }
    { print }
' "$PREFIX/app/${SLUG}.desktop" > "$DESKTOP"
chmod 0644 "$DESKTOP"
# Ancien nom du fichier .desktop : on le retire pour éviter un doublon dans le menu.
rm -f "$(dirname "$DESKTOP")/${SLUG}.desktop" 2>/dev/null || true

for size in $SIZES; do
    if [ -f "$PREFIX/app/icons/$size/${SLUG}.png" ]; then
        install -Dm0644 "$PREFIX/app/icons/$size/${SLUG}.png" \
            "$ICON_ROOT/${size}x${size}/apps/${SLUG}.png"
    fi
done
if [ -f "$PREFIX/app/icons/${SLUG}.png" ]; then
    install -Dm0644 "$PREFIX/app/icons/${SLUG}.png" "$ICON"
fi
gtk-update-icon-cache -f -t "$ICON_ROOT" >/dev/null 2>&1 || true
update-desktop-database "$(dirname "$DESKTOP")" >/dev/null 2>&1 || true

VERSION="$(cat "$PREFIX/app/version.txt" 2>/dev/null || echo "0.0.0")"
echo "PS5 Fedora - Waydroid Assistant $VERSION installé dans $PREFIX."
if PYTHONDONTWRITEBYTECODE=1 "$BIN" --version >/dev/null 2>&1; then
    echo "Lanceur vérifié : $SLUG $VERSION"
else
    echo "Attention : le lanceur n'a pas répondu correctement." >&2
    echo "Diagnostic : python3 -c 'import gi' && $BIN --version" >&2
fi
echo "Lance-le depuis le menu des applications ou avec : $SLUG"
echo "Désinstallation : sudo $PREFIX/app/install.sh --uninstall"
