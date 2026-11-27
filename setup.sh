#!/usr/bin/env bash
# Installs everything the experiment needs: Blender, a Python environment, the
# assets, and the people and motions built from them.
#
#   bash setup.sh
#
# Needs Linux on x86-64, an NVIDIA graphics card whose driver offers OptiX,
# Python 3.11 or newer and 3 GB of disk. Nothing is installed outside this
# folder except, where they are missing, a few system packages through apt.
#
# Everything goes into local/ here. ROBOT_HOME names another place for it, and
# ROBOT_CACHE another place for the downloaded archives alone (a disk that
# outlives the machine, say). PYTHON names the Python to build the environment
# from. Steps already done are skipped, so it is safe to run again.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export ROBOT_HOME="${ROBOT_HOME:-$REPO/local}"
export ROBOT_CACHE="${ROBOT_CACHE:-$ROBOT_HOME/cache}"
PYTHON="${PYTHON:-python3}"

BLENDER_VERSION=4.5.16
BLENDER_ARCHIVE="blender-${BLENDER_VERSION}-linux-x64.tar.xz"
BLENDER_URL="https://download.blender.org/release/Blender4.5/${BLENDER_ARCHIVE}"
BLENDER_SHA256=23432b064977908beb1ab4b7f32f024e7331105c875c187dce002aff84b10c11
BLENDER="$ROBOT_HOME/blender/blender"
# What Blender is linked against that a bare server may lack, as Ubuntu and Debian name the packages.
BLENDER_NEEDS="libx11-6 libxi6 libxfixes3 libxrender1 libxext6 libxkbcommon0 libsm6 libice6 libgl1"

install_packages() {    # through apt, as root or with sudo; elsewhere it says what is missing
    if command -v apt-get >/dev/null; then
        local as_root=""
        [ "$(id -u)" = 0 ] || as_root="sudo"
        $as_root apt-get update -qq && $as_root apt-get install -y -qq "$@"
    else
        echo "   missing and to be installed by hand (Debian's names): $*"
    fi
}

mkdir -p "$ROBOT_HOME" "$ROBOT_CACHE/downloads"

echo "== Blender $BLENDER_VERSION"
archive="$ROBOT_CACHE/downloads/$BLENDER_ARCHIVE"
if [ ! -x "$BLENDER" ]; then
    [ -f "$archive" ] || wget -q --show-progress -O "$archive" "$BLENDER_URL"
    echo "$BLENDER_SHA256  $archive" | sha256sum --check --quiet
    tar -xf "$archive" -C "$ROBOT_HOME"
    ln -sfn "blender-${BLENDER_VERSION}-linux-x64" "$ROBOT_HOME/blender"
fi
if ldd "$BLENDER" | grep -q "not found"; then
    # shellcheck disable=SC2086
    install_packages $BLENDER_NEEDS
fi
"$BLENDER" --version | head -1

echo "== ffmpeg, for replay videos, and the DejaVu fonts, for tables and maps"
missing=()
command -v ffmpeg >/dev/null || missing+=(ffmpeg)
[ -f /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf ] || missing+=(fonts-dejavu-core)
[ ${#missing[@]} -eq 0 ] || install_packages "${missing[@]}"

echo "== Python environment"
if [ ! -x "$ROBOT_HOME/venv/bin/python" ]; then
    "$PYTHON" -m venv "$ROBOT_HOME/venv"
fi
"$ROBOT_HOME/venv/bin/pip" install --quiet -r "$REPO/requirements.txt"

echo "== Assets (ASSETS.md lists their sources and licences)"
"$ROBOT_HOME/venv/bin/python" "$REPO/src/fetch_assets.py"

echo "== What is built once from the assets (the people, then their motions), into $ROBOT_HOME/built"
mkdir -p "$ROBOT_HOME/built"
# The scripts run in name order (the people before their motions); plain byte order, whatever the locale.
export LC_COLLATE=C
for script in "$REPO"/in_blender/build_*.py; do
    echo "   $(basename "$script")"
    log="$ROBOT_HOME/built/$(basename "$script" .py).log"
    # Without --python-exit-code Blender reports success even when the script has raised.
    "$BLENDER" --background --factory-startup --disable-autoexec --python-exit-code 1 --python "$script" > "$log" 2>&1 \
        || { echo "   failed, see $log"; exit 1; }
done

command -v nvidia-smi >/dev/null || echo "Note: no NVIDIA driver was found on this machine. Rendering needs one."
echo "Done. Run things with $ROBOT_HOME/venv/bin/python"
