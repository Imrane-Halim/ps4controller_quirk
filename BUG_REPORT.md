# Bug Report Draft: MediaTek MT7922 (`0489:e0d8`) BR/EDR Inquiry & Paging Fails on Clone DualShock 4

**Suggested tracker:**
- Kernel Bugzilla: https://bugzilla.kernel.org/ (Product: `Drivers`, Component: `Bluetooth`)
- Fedora Bugzilla: https://bugzilla.redhat.com/ (Product: `Fedora`, Component: `kernel` or `linux-firmware`)

---

## Summary
MediaTek MT7922 Bluetooth 5.2 (`0489:e0d8`, `btusb`/`btmtk`) fails to discover or page a BR/EDR gamepad (`41:42:7D:4C:5C:BB`, `"Wireless Controller"`, Limited Discoverable) on kernel `7.3.9-300.fc45.x86_64`, while Android and Windows connect to the same controller immediately.

## Hardware & Software Environment
- **OS / Kernel:** Fedora 45, `7.3.9-300.fc45.x86_64`
- **BlueZ:** `5.88`
- **Bluetooth Controller:** `0489:e0d8` Foxconn / Hon Hai Bluetooth 5.2 Adapter [MediaTek MT7922]
- **Firmware:** `mediatek/BT_RAM_CODE_MT7922_1_1_hdr.bin`
  - `BT HW ver: 0x7922, SW ver: 0x008a, Build Time: 20261027203403`
- **Target Device:** Clone/third-party DualShock 4 (`41:42:7D:4C:5C:BB`, `"Wireless Controller"`, BR/EDR, Class `0x000508`, UUID `00001124-0000-1000-8000-00805f9b34fb`, **Limited discoverability: true**)
- **Related USB ID of same controller:** `054c:09cc`

## Symptoms
1. The controller works over Bluetooth with both an Android phone and a Windows desktop.
2. On Fedora with the MT7922 adapter:
   - `bluetoothctl scan bredr` (and raw HCI Inquiry) returns zero inquiry results for the controller while it is actively in pairing mode (Share + PS, rapid double-flash), with phone Bluetooth turned off.
   - Disabling Wi-Fi (2.4 GHz channel 6) did not change the result.
   - Disabling `btusb` USB autosuspend (`options btusb enable_autosuspend=n`) and performing a full cold power-cycle (30s drain) eliminated earlier `ACL packet for unknown connection handle 3837` / firmware reload events, but did not fix inquiry or paging.
   - Note: another BR/EDR device (`50:E4:78:EE:40:E1`, `GoogleTV9234`, class `0x28043c`) was intermittently visible.
   - Direct paging (`hcitool cc` / `hcitool name` / `hcitool info`) to `41:42:7D:4C:5C:BB` fails with `Page Timeout (0x04)` or leaves a stalled ACL link (`handle 3840 state 2 lm CENTRAL`) where `Read Remote Supported Features` returns `0x00 0x00 0x00 0x00 0x00 0x00 0x00 0x00` and `Authentication Requested` returns `Unknown Connection Identifier (0x02)` / `Input/output error`.

## Raw HCI Evidence
Both genuine `LIAC (0x9e8b00)` and `GIAC (0x9e8b33)` raw HCI Inquiry commands (bypassing BlueZ and `hcitool`) succeeded at the HCI command layer and returned 0 devices:

```text
Sending HCI Inquiry on hci0 with LAP=0x9e8b00 (bytes=008b9e) for 10.24s ...
Command Status: 0x00 (OK)
Inquiry Complete: status=0x00, found 0 device(s).

Sending HCI Inquiry on hci0 with LAP=0x9e8b33 (bytes=338b9e) for 10.24s ...
Command Status: 0x00 (OK)
Inquiry Complete: status=0x00, found 0 device(s).
```

*(Note: `hcitool inq --iac=liac` in BlueZ 5.88 `bluez-deprecated` was also observed sending `0x9e8b33` GIAC instead of `0x9e8b00` LIAC in `btmon`.)*

Direct connection trace from `btmon`:
```text
< HCI Command: Create Connection (0x01|0x0005) plen 13      #4 [hci0] 11.880834
        Address: 41:42:7D:4C:5C:BB (OUI 41-42-7D)
        Packet type: 0xcc18
        Page scan repetition mode: R2 (0x02)
        Page scan mode: Mandatory (0x00)
        Clock offset: 0x0000
        Role switch: Allow peripheral (0x01)
> HCI Event: Command Status (0x0f) plen 4                   #5 [hci0] 11.881602
      Create Connection (0x01|0x0005) ncmd 1 #4 (0.768 msec)
        Status: Success (0x00)
> HCI Event: Connect Complete (0x03) plen 11                #6 [hci0] 19.572100
        Request: #4 (7691.266 msec)
        Status: Page Timeout (0x04)
```

## Diagnostic Tools Used
- https://github.com/Imrane-Halim/ps4controller_quirk (`liac_probe.py`, `bt_capture.sh`)

## Expected Behavior
MT7922 (`0489:e0d8`) should discover the limited-discoverable BR/EDR gamepad during `LIAC (0x9e8b00)` inquiry and complete a standard BR/EDR connection/authentication handshake.

## Workaround
Using the controller over USB works cleanly once its broken USB audio interface (`snd-usb-audio`, class `01`) is unbound/disabled via udev + WirePlumber rules (included in the repository above).
