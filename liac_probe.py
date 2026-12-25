#!/usr/bin/env python3
"""
Send a genuine Bluetooth Classic Limited Inquiry (LIAC 0x9e8b00) over a raw HCI
socket, bypassing BlueZ/hcitool's GIAC-only (0x9e8b33) inquiry bug.

Usage:
    sudo python3 liac_probe.py [hci_index] [lap_hex] [duration_units_1_28s]

Defaults:
    hci_index = 0
    lap_hex   = 9e8b00   (LIAC - Limited Inquiry Access Code)
    duration  = 8        (8 * 1.28s = 10.24s)
"""

import socket
import struct
import sys

BTPROTO_HCI = 1
SOL_HCI = 0
HCI_FILTER = 2

OGF_LINK_CTL = 0x01
OCF_INQUIRY = 0x0001
HCI_COMMAND_PKT = 0x01
HCI_EVENT_PKT = 0x04

EVT_INQUIRY_COMPLETE = 0x01
EVT_INQUIRY_RESULT = 0x02
EVT_INQUIRY_RESULT_WITH_RSSI = 0x22
EVT_EXTENDED_INQUIRY_RESULT = 0x2F
EVT_CMD_STATUS = 0x0F


def fmt_bdaddr(raw: bytes) -> str:
    return ":".join(f"{b:02X}" for b in reversed(raw))


def main() -> int:
    dev_id = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    lap_hex = sys.argv[2] if len(sys.argv) > 2 else "9e8b00"
    length = int(sys.argv[3]) if len(sys.argv) > 3 else 8

    lap_val = int(lap_hex, 16)
    lap_le = struct.pack("<I", lap_val)[:3]  # 0x9e8b00 -> b'\x00\x8b\x9e'

    sock = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_RAW, BTPROTO_HCI)
    sock.bind((dev_id,))
    sock.settimeout(length * 1.28 + 5.0)

    # struct hci_filter: uint32 type_mask, uint32 event_mask[2], uint16 opcode (+2B struct pad = 16B)
    flt = struct.pack("<IIIHH", 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF, 0, 0)
    sock.setsockopt(SOL_HCI, HCI_FILTER, flt)

    opcode = (OGF_LINK_CTL << 10) | OCF_INQUIRY
    params = lap_le + struct.pack("<BB", length, 0)  # num_responses = 0 (unlimited)
    pkt = struct.pack("<BHB", HCI_COMMAND_PKT, opcode, len(params)) + params

    print(f"Sending HCI Inquiry on hci{dev_id} with LAP=0x{lap_val:06x} "
          f"(bytes={lap_le.hex()}) for {length * 1.28:.2f}s ...")
    sock.send(pkt)

    found = set()
    try:
        while True:
            data = sock.recv(1024)
            if not data or data[0] != HCI_EVENT_PKT:
                continue
            evt, plen = struct.unpack_from("<BB", data, 1)
            payload = data[3 : 3 + plen]

            if evt == EVT_CMD_STATUS:
                status, _ncmd, op = struct.unpack_from("<BBH", payload, 0)
                if op == opcode:
                    print(f"Command Status: 0x{status:02x} ({'OK' if status == 0 else 'ERROR'})")
                    if status != 0:
                        return 1

            elif evt == EVT_INQUIRY_RESULT:
                n = payload[0]
                for i in range(n):
                    off = 1 + i * 14
                    addr = fmt_bdaddr(payload[off : off + 6])
                    psrm = payload[off + 6]
                    cod = struct.unpack_from("<I", payload[off + 9 : off + 12] + b"\x00")[0]
                    clk = struct.unpack_from("<H", payload, off + 12)[0]
                    if addr not in found:
                        found.add(addr)
                        print(f"  [INQ]  {addr}  psrm=R{psrm}  class=0x{cod:06x}  clkoff=0x{clk:04x}")

            elif evt == EVT_INQUIRY_RESULT_WITH_RSSI:
                n = payload[0]
                for i in range(n):
                    off = 1 + i * 14
                    addr = fmt_bdaddr(payload[off : off + 6])
                    psrm = payload[off + 6]
                    cod = struct.unpack_from("<I", payload[off + 8 : off + 11] + b"\x00")[0]
                    clk = struct.unpack_from("<H", payload, off + 11)[0]
                    rssi = struct.unpack_from("<b", payload, off + 13)[0]
                    if addr not in found:
                        found.add(addr)
                        print(f"  [RSSI] {addr}  psrm=R{psrm}  class=0x{cod:06x}  clkoff=0x{clk:04x}  rssi={rssi} dBm")

            elif evt == EVT_EXTENDED_INQUIRY_RESULT:
                addr = fmt_bdaddr(payload[1:7])
                psrm = payload[7]
                cod = struct.unpack_from("<I", payload[9:12] + b"\x00")[0]
                clk = struct.unpack_from("<H", payload, 12)[0]
                rssi = struct.unpack_from("<b", payload, 14)[0]
                if addr not in found:
                    found.add(addr)
                    print(f"  [EIR]  {addr}  psrm=R{psrm}  class=0x{cod:06x}  clkoff=0x{clk:04x}  rssi={rssi} dBm")

            elif evt == EVT_INQUIRY_COMPLETE:
                status = payload[0]
                print(f"Inquiry Complete: status=0x{status:02x}, found {len(found)} device(s).")
                break
    except socket.timeout:
        print(f"Timed out waiting for Inquiry Complete (found {len(found)} device(s)).")
    finally:
        sock.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
