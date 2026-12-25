# PS4 Clone DualShock 4 Fix (Linux / Fedora)

Fix for third-party/clone DualShock 4 controllers (`054c:09cc`) that connect over USB with `hid_playstation` and then crash the USB host controller (`xhci_hcd`) seconds later when Linux tries to open the controller's broken fake USB audio interface (`snd-usb-audio`).

## Who Needs This?

You may benefit from this fix if you are on **Linux** (especially **Fedora / PipeWire / WirePlumber 0.5+**) using a **third-party or clone PS4 DualShock 4 controller** (reporting USB ID `054c:09cc`) and you see any of these symptoms:

- The controller connects over USB, shows up briefly as `Wireless Controller`, then stops responding (light bar goes amber/yellow charging-only).
- Games and [hardwaretester.com/gamepad](https://hardwaretester.com/gamepad) don't detect it, or `/dev/input/js0` disappears after 10–30 seconds.
- Other devices sharing the same USB root hub (such as your **webcam** or **internal Bluetooth adapter**) suddenly disconnect until you reboot.
- Your kernel log (`journalctl -k -b`) shows errors like:
  ```text
  usbcore: registered new interface driver snd-usb-audio
  xhci_hcd 0000:07:00.4: Timeout while waiting for configure endpoint command
  usb 3-2: Not enough bandwidth for altsetting 1
  usb 3-2: 1:1: usb_set_interface failed (-62)
  usb 3-2: USB disconnect, device number 4
  ```
  or earlier:
  ```text
  playstation 0003:054C:09CC.0007: Failed to retrieve feature with reportID 163: -110
  usb usb1-port2: disabled by hub (EMI?), re-enabling...
  ```

## What Happened?

A DualShock 4 exposes two main things over USB:
1. **HID Gamepad interface** (USB interface class `03`) — handled by `hid_playstation`. This worked cleanly.
2. **3.5mm headset USB Audio interface** (USB interface class `01`) — handled by `snd-usb-audio` and probed by PipeWire / WirePlumber.

On this clone controller, the USB audio endpoint is broken. The moment WirePlumber/PipeWire tried to configure it (`1:1: usb_set_interface`), the clone stalled `xhci_hcd`, causing the kernel to reset/disconnect the entire USB bus — taking the controller (and anything else sharing that hub, like a webcam or Bluetooth chip) offline.

Once the audio interface is blocked, the gamepad interface stays rock-solid with zero errors.

## What This Fix Does

1. **udev rule (`99-ds4-clone-no-audio.rules`)**: Immediately unbinds `snd-usb-audio` from `054c:09cc` USB Audio Class (`01`) interfaces only, and sets `PULSE_IGNORE=1` / `ACP_IGNORE=1`. The gamepad HID interface (`03`) is left completely untouched.
2. **WirePlumber 0.5 rule (`51-disable-ds4-audio.conf`)**: Sets `device.disabled = true` for `alsa_card.usb-Sony_Interactive_Entertainment_Wireless_Controller.*` so PipeWire never probes it.

> **Trade-off:** Audio through the controller's 3.5mm headphone jack is disabled over USB. The buttons, sticks, triggers, touchpad, and motion sensors all work normally.

## Install

```bash
git clone git@github.com:Imrane-Halim/ps4controller_quirk.git
cd ps4controller_quirk
chmod +x install.sh uninstall.sh
./install.sh
```

Reboot once if your USB bus/webcam/Bluetooth already dropped earlier, then plug the controller in.

## Verify

```bash
lsusb | grep 054c
ls -la /dev/input/js*
journalctl -k -b | grep -iE "usb_set_interface|Registered DualShock4"
```

You should see `Registered DualShock4 controller` with no `usb_set_interface` errors, and `/dev/input/js0` should stay present and work on [hardwaretester.com/gamepad](https://hardwaretester.com/gamepad).

## Uninstall

```bash
./uninstall.sh
```

## Note on Bluetooth

This fix is specifically for the **USB audio crash**. On the same clone (`41:42:7D:4C:5C:BB`) paired with a **MediaTek MT7922 (`0489:e0d8`)** Bluetooth adapter on Linux:
- The controller advertises with **`Limited discoverability: true` (`LIAC` `0x9e8b00`)**, whereas `bluetoothctl scan` sends **General Inquiry (`GIAC` `0x9e8b33`)**.
- Even when paged directly with `hcitool`, the MT7922 stalled at `state 2` and failed authentication with `Input/output error`.
- Using USB with this fix avoids the Bluetooth issue entirely.
