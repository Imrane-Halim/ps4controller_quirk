#!/usr/bin/env bash
set -euo pipefail

MAC="${1:-41:42:7D:4C:5C:BB}"
OUT="${2:-/home/imrane/Work/ps4controller/ds4.btsnoop}"

echo "Caching sudo credentials..."
sudo -v

echo "Enabling pairable/discoverable on hci0..."
bluetoothctl pairable on >/dev/null
bluetoothctl discoverable on >/dev/null

echo "Starting btmon capture to $OUT ..."
sudo btmon -w "$OUT" >/dev/null 2>&1 &
BTMON_PID=$!
sleep 1

cleanup() {
    sudo kill "$BTMON_PID" 2>/dev/null || true
    wait "$BTMON_PID" 2>/dev/null || true
    sudo chown "$USER:$USER" "$OUT" 2>/dev/null || true
}
trap cleanup EXIT

echo ""
echo "=== 1/3 Limited Inquiry (LIAC 0x9e8b00) ==="
sudo hcitool inq --iac=liac || true

echo ""
echo "=== 2/3 Direct Connect + Info ($MAC) ==="
sudo hcitool cc "$MAC" || true
sleep 1
sudo hcitool con || true
sudo hcitool info "$MAC" || true

echo ""
echo "=== 3/3 Direct Name + Auth ($MAC) ==="
sudo hcitool name "$MAC" || true
sudo hcitool auth "$MAC" || true

echo ""
echo "Saved trace to $OUT"
