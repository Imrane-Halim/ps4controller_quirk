#!/usr/bin/env bash
set -euo pipefail

echo "Removing udev rule..."
sudo rm -f /etc/udev/rules.d/99-ds4-clone-no-audio.rules
sudo udevadm control --reload-rules

echo "Removing WirePlumber rule..."
rm -f "$HOME/.config/wireplumber/wireplumber.conf.d/51-disable-ds4-audio.conf"
systemctl --user restart wireplumber

echo "Uninstalled cleanly."
