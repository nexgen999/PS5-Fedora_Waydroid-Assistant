"""Commandes et analyse Waydroid, sans dépendance GTK (testable seul)."""

from __future__ import annotations

import shlex
import shutil
from dataclasses import dataclass
from pathlib import Path

TOOL = "waydroid"
SERVICE = "waydroid-container.service"
OTA_SYSTEM = "https://ota.waydro.id/system"
OTA_VENDOR = "https://ota.waydro.id/vendor"

SYSTEM_TYPES = ("VANILLA", "GAPPS", "FOSS")
ROM_TYPES = ("lineage", "bliss")

# Fichier de configuration Waydroid (doc : VM / GPU non pris en charge).
CFG_PATH = Path("/var/lib/waydroid/waydroid.cfg")
SOFTWARE_GRALLOC = "ro.hardware.gralloc=default"
SOFTWARE_EGL = "ro.hardware.egl=swiftshader"

# Résolutions proposées (largeur, hauteur).
RESOLUTION_PRESETS: tuple[tuple[int, int], ...] = (
    (1920, 1080),
    (1600, 900),
    (1280, 720),
    (2560, 1440),
    (2560, 1600),
    (1024, 768),
    (1080, 1920),
    (720, 1280),
)

# Densités (DPI) proposées ; 213 est la valeur d'origine de Waydroid.
DPI_PRESETS: tuple[int, ...] = (160, 200, 213, 240, 280, 320, 420)
DEFAULT_DPI = 213


@dataclass(frozen=True)
class Prop:
    """Propriété Android Waydroid modifiable depuis l'interface."""

    name: str  # nom complet, ex. persist.waydroid.multi_windows
    kind: str  # "bool", "str", "int"
    default: str  # valeur par défaut (chaîne vide = non définie)
    title_key: str
    desc_key: str

    @property
    def short(self) -> str:
        return self.name.replace("persist.waydroid.", "")


P = "persist.waydroid."
BOOL_PROPS: tuple[Prop, ...] = (
    Prop(P + "suspend", "bool", "true", "prop.suspend", "prop.suspend_desc"),
    Prop(P + "uevent", "bool", "false", "prop.uevent", "prop.uevent_desc"),
    Prop(P + "reverse_scrolling", "bool", "false", "prop.reverse_scrolling", "prop.reverse_scrolling_desc"),
    Prop(P + "cursor_on_subsurface", "bool", "false", "prop.cursor_on_subsurface", "prop.cursor_on_subsurface_desc"),
    Prop(P + "invert_colors", "bool", "false", "prop.invert_colors", "prop.invert_colors_desc"),
    Prop(P + "no_presentation", "bool", "false", "prop.no_presentation", "prop.no_presentation_desc"),
    Prop(P + "cursor_force_shm", "bool", "false", "prop.cursor_force_shm", "prop.cursor_force_shm_desc"),
    Prop(P + "no_background_subsurface", "bool", "false", "prop.no_background_subsurface", "prop.no_background_subsurface_desc"),
    Prop(P + "use_subsurface", "bool", "false", "prop.use_subsurface", "prop.use_subsurface_desc"),
)
STRING_PROPS: tuple[Prop, ...] = (
    Prop(P + "fake_touch", "str", "", "prop.fake_touch", "prop.fake_touch_desc"),
    Prop(P + "fake_wifi", "str", "", "prop.fake_wifi", "prop.fake_wifi_desc"),
)
INT_PROPS: tuple[Prop, ...] = (
    Prop(P + "width_padding", "int", "0", "prop.width_padding", "prop.width_padding_desc"),
    Prop(P + "height_padding", "int", "0", "prop.height_padding", "prop.height_padding_desc"),
)
ALL_PROPS: tuple[Prop, ...] = (*BOOL_PROPS, *STRING_PROPS, *INT_PROPS)
PROP_BY_NAME = {prop.name: prop for prop in ALL_PROPS}

MULTI_WINDOWS = P + "multi_windows"
WIDTH = P + "width"
HEIGHT = P + "height"
WIDTH_PADDING = P + "width_padding"
HEIGHT_PADDING = P + "height_padding"


def has_waydroid() -> bool:
    return shutil.which(TOOL) is not None


# --------------------------------------------------------------------- lecture


def parse_status(text: str) -> dict[str, str]:
    """Analyse la sortie de ``waydroid status`` (clé → valeur)."""
    result: dict[str, str] = {}
    for raw in (text or "").splitlines():
        line = raw.strip()
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip().lower().replace(" ", "_")
        result[key] = value.strip()
    return result


def parse_app_list(text: str) -> list[dict[str, str]]:
    """Analyse ``waydroid app list`` en liste de {package, label, categories}."""
    apps: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.lower().startswith("name:"):
            if current and current.get("package"):
                apps.append(current)
            current = {
                "package": line.split(":", 1)[1].strip(),
                "label": "",
                "categories": "",
            }
        elif current is None:
            continue
        elif line.lower().startswith("label:"):
            current["label"] = line.split(":", 1)[1].strip()
        elif line.lower().startswith("categories:"):
            current["categories"] = line.split(":", 1)[1].strip()
    if current and current.get("package"):
        apps.append(current)
    for app in apps:
        if not app["label"]:
            app["label"] = app["package"].rsplit(".", 1)[-1].capitalize()
    apps.sort(key=lambda item: (item["label"].casefold(), item["package"]))
    return apps


def parse_prop_get(text: str) -> str:
    """Valeur renvoyée par ``waydroid prop get`` (vide si non définie)."""
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    return lines[-1] if lines else ""


def parse_bool(value: str, default: bool = False) -> bool:
    lowered = (value or "").strip().lower()
    if lowered in ("1", "true", "yes", "on"):
        return True
    if lowered in ("0", "false", "no", "off"):
        return False
    return default


def parse_display_value(text: str, marker: str) -> str:
    """Lit ``wm size`` / ``wm density`` : renvoie la valeur « Override » ou « Physical »."""
    override = ""
    physical = ""
    for raw in (text or "").splitlines():
        line = raw.strip()
        lowered = line.lower()
        if lowered.startswith("override"):
            override = line.split(":", 1)[-1].strip()
        elif lowered.startswith("physical"):
            physical = line.split(":", 1)[-1].strip()
    return override or physical


def parse_size(text: str) -> tuple[int, int] | None:
    value = parse_display_value(text, "size").lower().replace(" ", "")
    if "x" not in value:
        return None
    width, _, height = value.partition("x")
    digits_w = "".join(char for char in width if char.isdigit())
    digits_h = "".join(char for char in height if char.isdigit())
    if not digits_w or not digits_h:
        return None
    return int(digits_w), int(digits_h)


def parse_density(text: str) -> int | None:
    value = parse_display_value(text, "density")
    digits = "".join(char for char in value if char.isdigit())
    return int(digits) if digits else None


# ------------------------------------------------------------------- commandes


def install_pkg() -> list[str]:
    return ["dnf", "install", "-y", TOOL]


def remove_pkg() -> list[str]:
    return ["dnf", "remove", "-y", TOOL]


def package_version() -> list[str]:
    return ["rpm", "-q", "--qf", "%{VERSION}-%{RELEASE}", TOOL]


def service(action: str) -> list[str]:
    return ["systemctl", action, SERVICE]


def is_active_service() -> list[str]:
    return ["systemctl", "is-active", SERVICE]


def init_image(system_type: str, force: bool = False, rom_type: str = "lineage") -> list[str]:
    argv = [TOOL, "init", "-c", OTA_SYSTEM, "-v", OTA_VENDOR, "-r", rom_type, "-s", system_type]
    if force:
        argv.append("-f")
    return argv


def upgrade_images(props_only: bool = False) -> list[str]:
    """Mise à jour des images ; ``props_only`` ajoute ``-o`` (relit waydroid.cfg)."""
    argv = [TOOL, "upgrade"]
    if props_only:
        argv.append("-o")
    return argv


def reset_script(home: Path, system_type: str = "VANILLA", rom_type: str = "lineage") -> list[str]:
    """Réinitialisation complète (données Android effacées) en une commande root."""
    home_text = str(home)
    script = "; ".join(
        [
            f"systemctl stop {SERVICE}",
            "rm -rf /var/lib/waydroid",
            f"rm -rf {shlex.quote(home_text + '/.local/share/waydroid')}",
            f"rm -f {shlex.quote(home_text)}/.local/share/applications/*aydroid*",
            f"{TOOL} init -f -c {OTA_SYSTEM} -v {OTA_VENDOR} -r {rom_type} -s {system_type}",
            f"systemctl start {SERVICE}",
        ]
    )
    return ["sh", "-c", script]


def container_action(action: str) -> list[str]:
    """Contrôle direct du conteneur : start, stop, restart, freeze, unfreeze."""
    return [TOOL, "container", action]


def log_follow(lines: int = 200) -> list[str]:
    return [TOOL, "log", "-n", str(lines)]


def log_clear() -> list[str]:
    return [TOOL, "log", "-c"]


def logcat() -> list[str]:
    return [TOOL, "logcat"]


def service_status() -> list[str]:
    return ["systemctl", "status", SERVICE, "--no-pager", "-l"]


def kernel_check() -> list[str]:
    """Vérifie le support binder / ashmem / memfd du noyau (documentation Waydroid)."""
    script = 'grep -i -e android -e memfd -e ashmem "/boot/config-$(uname -r)" | head -40'
    return ["sh", "-c", script]


def network_info() -> list[str]:
    return ["ip", "addr", "show"]


def firewalld_trusted_script() -> list[str]:
    """Ajoute waydroid0 à la zone firewalld « trusted » (documentation réseau)."""
    script = (
        "firewall-cmd --zone=trusted --add-interface=waydroid0 --permanent && "
        "firewall-cmd --reload"
    )
    return ["sh", "-c", script]


def android_id_script() -> list[str]:
    """Lit l'android_id pour la certification Google Play (documentation FAQ)."""
    script = "sqlite3 /data/data/*/*/gservices.db 'select value from main where name = \"android_id\";'"
    return [TOOL, "shell", "--", "sh", "-c", script]


def patch_waydroid_cfg(text: str, software: bool) -> str:
    """Ajoute ou retire les lignes SwiftShader dans la section [properties]."""
    lines = text.splitlines()
    keys = ("ro.hardware.gralloc", "ro.hardware.egl")
    kept = [line for line in lines if not any(line.strip().startswith(key + "=") for key in keys)]
    if not software:
        return "\n".join(kept) + ("\n" if text.endswith("\n") and kept else "")
    # Retrouve la section [properties] (ou l'ajoute à la fin).
    start = None
    for index, line in enumerate(kept):
        if line.strip() == "[properties]":
            start = index
            break
    if start is None:
        if kept and kept[-1].strip():
            kept.append("")
        kept.append("[properties]")
        start = len(kept) - 1
    insert_at = start + 1
    for index in range(start + 1, len(kept)):
        stripped = kept[index].strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            break
        insert_at = index + 1
    kept[insert_at:insert_at] = [SOFTWARE_GRALLOC, SOFTWARE_EGL]
    return "\n".join(kept) + "\n"


def prop_get(prop: str) -> list[str]:
    return [TOOL, "prop", "get", prop]


def prop_set(prop: str, value: str) -> list[str]:
    return [TOOL, "prop", "set", prop, value]


def prop_unset(prop: str) -> list[str]:
    return [TOOL, "prop", "set", prop, ""]


def app_list() -> list[str]:
    return [TOOL, "app", "list"]


def app_install(apk: str | Path) -> list[str]:
    return [TOOL, "app", "install", str(apk)]


def app_remove(package: str) -> list[str]:
    return [TOOL, "app", "remove", package]


def app_launch(package: str) -> list[str]:
    return [TOOL, "app", "launch", package]


def show_ui() -> list[str]:
    return [TOOL, "show-full-ui"]


def session_stop() -> list[str]:
    return [TOOL, "session", "stop"]


def session_start() -> list[str]:
    return [TOOL, "session", "start"]


def restart_steps() -> list[tuple[list[str], bool]]:
    """Arrête la session puis redémarre le conteneur (après un prop set)."""
    return [(session_stop(), False), (service("restart"), True)]


# Modes prêts à l'emploi : (largeur, hauteur, DPI).
DEVICE_MODES: dict[str, tuple[int, int, int]] = {
    "tablet": (1920, 1080, 160),
    "phone": (540, 960, 240),
}


def device_mode_steps(mode: str) -> list[tuple[list[str], bool]]:
    """Mode tablette ou téléphone : résolution, DPI, arrêt session et redémarrage."""
    width, height, dpi = DEVICE_MODES[mode]
    steps: list[tuple[list[str], bool]] = [
        (prop_set(WIDTH, str(width)), False),
        (prop_set(HEIGHT, str(height)), False),
        (prop_set(WIDTH_PADDING, "0"), False),
        (prop_set(HEIGHT_PADDING, "0"), False),
    ]
    steps.extend(restart_steps())
    steps.append((wm_density(dpi), True))
    return steps


def accelerometer_rotation(enabled: bool) -> list[str]:
    """Autorise (1) ou bloque (0) la rotation automatique de l'écran."""
    return [TOOL, "shell", "--", "settings", "put", "system", "accelerometer_rotation", "1" if enabled else "0"]


def rotation_lock_steps(allow: bool) -> list[tuple[list[str], bool]]:
    """Bloque ou réactive la rotation automatique, puis redémarre la session."""
    steps: list[tuple[list[str], bool]] = [
        (prop_set("persist.waydroid.invert_colors", "false"), False),
        (accelerometer_rotation(allow), True),
    ]
    steps.extend(restart_steps())
    return steps


def status() -> list[str]:
    return [TOOL, "status"]


def wm_size(width: int, height: int) -> list[str]:
    return [TOOL, "shell", "--", "wm", "size", f"{width}x{height}"]


def wm_size_reset() -> list[str]:
    return [TOOL, "shell", "--", "wm", "size", "reset"]


def wm_density(dpi: int) -> list[str]:
    return [TOOL, "shell", "--", "wm", "density", str(dpi)]


def wm_density_reset() -> list[str]:
    return [TOOL, "shell", "--", "wm", "density", "reset"]


def wm_size_query() -> list[str]:
    return [TOOL, "shell", "--", "wm", "size"]


def wm_density_query() -> list[str]:
    return [TOOL, "shell", "--", "wm", "density"]


def network_forward() -> list[str]:
    """Correctif réseau demandé : ``iptables -P FORWARD ACCEPT``."""
    return ["iptables", "-P", "FORWARD", "ACCEPT"]


def network_forward_check() -> list[str]:
    return ["sh", "-c", "iptables --list-rules | grep -i forward || true"]


def ip_forward_now() -> list[str]:
    return ["sysctl", "-w", "net.ipv4.ip_forward=1"]


def ip_forward_reload() -> list[str]:
    return ["sysctl", "--system"]


def mount_script(source: Path, target: Path, uid: int | None = None) -> list[str]:
    """Monte ``source`` sur ``target`` (création du dossier cible si besoin).

    Avec ``uid``, utilise ``bindfs --mirror=<uid>`` pour que le dossier monté
    appartienne à l'utilisateur, même si la source appartient à root
    (stockage Android) ; ``bindfs`` est installé par DNF si absent, avec
    repli sur ``mount --bind``.
    """
    if uid is None:
        script = 'mkdir -p "$1" && mount --bind "$2" "$1"'
        return ["sh", "-c", script, "sh", str(target), str(source)]
    script = (
        'mkdir -p "$1" || exit 1; '
        'if ! command -v bindfs >/dev/null 2>&1; then '
        '  dnf install -y bindfs >/dev/null 2>&1 || true; '
        'fi; '
        'if command -v bindfs >/dev/null 2>&1; then '
        '  bindfs --mirror="$2" "$3" "$1"; '
        'else '
        '  mount --bind "$3" "$1"; '
        'fi'
    )
    return ["sh", "-c", script, "sh", str(target), str(uid), str(source)]


def umount_argv(mount_point: Path) -> list[str]:
    return ["umount", str(mount_point)]


def mountpoint_check(mount_point: Path) -> list[str]:
    return ["mountpoint", "-q", str(mount_point)]


def multi_windows_script(enable: bool) -> list[str]:
    """Active/désactive le mode multi-fenêtres puis redémarre le service."""
    value = "true" if enable else "false"
    return ["sh", "-c", f"{TOOL} prop set {MULTI_WINDOWS} {value} && systemctl restart {SERVICE}"]


def display_apply_script(width: int, height: int) -> list[str]:
    """Applique une résolution de fenêtre Waydroid puis redémarre le service."""
    commands = [
        f"{TOOL} prop set {WIDTH} {width}",
        f"{TOOL} prop set {HEIGHT} {height}",
        f"{TOOL} prop set {WIDTH_PADDING} 0",
        f"{TOOL} prop set {HEIGHT_PADDING} 0",
        f"systemctl restart {SERVICE}",
    ]
    return ["sh", "-c", " && ".join(commands)]


def display_reset_script() -> list[str]:
    """Remet la résolution et le DPI d'origine (commandes officielles)."""
    commands = [
        f"{TOOL} shell -- wm size reset",
        f"{TOOL} shell -- wm density reset",
        f'{TOOL} prop set {WIDTH} ""',
        f'{TOOL} prop set {HEIGHT} ""',
        f'{TOOL} prop set {WIDTH_PADDING} ""',
        f'{TOOL} prop set {HEIGHT_PADDING} ""',
        f"systemctl restart {SERVICE}",
    ]
    return ["sh", "-c", " ; ".join(commands)]


# ---------------------------------------------------------------------- état


def read_state(runner) -> dict[str, object]:
    """État Waydroid pour l'interface : paquet, service, session, image."""
    state: dict[str, object] = {
        "installed": has_waydroid(),
        "package_version": "",
        "service": "inactive",
        "session": "",
        "container": "",
        "vendor_type": "",
        "layer": "",
    }
    if shutil.which("rpm"):
        ok, out = runner.capture(package_version(), timeout=10)
        state["package_version"] = out.strip() if ok and out.strip() else ""
        if state["package_version"]:
            state["installed"] = True
    if shutil.which("systemctl"):
        ok, out = runner.capture(is_active_service(), timeout=10)
        state["service"] = out.strip() or ("active" if ok else "inactive")
    if state["installed"]:
        ok, out = runner.capture(status(), timeout=15)
        if ok:
            parsed = parse_status(out)
            state["session"] = parsed.get("session", "")
            state["container"] = parsed.get("container", "")
            state["vendor_type"] = parsed.get("vendor_type", "")
            state["layer"] = parsed.get("waydroid_layer", "")
    return state


def service_running(state: dict[str, object]) -> bool:
    return str(state.get("service") or "").lower() == "active"


def session_running(state: dict[str, object]) -> bool:
    return str(state.get("session") or "").upper() == "RUNNING"
