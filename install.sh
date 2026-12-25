#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Installing udev rule to /etc/udev/rules.d/99-ds4-clone-no-audio.rules..."
sudo cp "$DIR/99-ds4-clone-no-audio.rules" /etc/udev/rules.d/99-ds4-clone-no-audio.rules
sudo udevadm control --reload-rules

echo "Installing WirePlumber rule to ~/.config/wireplumber/wireplumber.conf.d/51-disable-ds4-audio.conf..."
mkdir -p "$HOME/.config/wireplumber/wireplumber.conf.d"
cp "$DIR/51-disable-ds4-audio.conf" "$HOME/.config/wireplumber/wireplumber.conf.d/51-disable-ds4-audio.conf"
systemctl --user restart wireplumber

echo "Done! Unplug and replug your controller over USB (reboot first if usb3/camera dropped)."
