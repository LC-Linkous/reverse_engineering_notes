"""
Reference pcapng decoder: every block, and every option in it.

    python pcapng_dump.py                     # ../bench3-ticket4471.pcapng
    python pcapng_dump.py capture.pcapng --packets   # also list each packet block
"""

import argparse
import datetime as dt
import ipaddress
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))

LINKTYPES = {1: "Ethernet", 101: "Raw IP", 105: "802.11", 113: "Linux cooked (SLL)", 127: "802.11 + radiotap",
             187: "Bluetooth HCI H4", 220: "USB (Linux mmapped)", 249: "USBPcap", 276: "Linux cooked v2 (SLL2)"}

OPT_NAMES = {
    "common": {1: "comment"},
    "SHB": {2: "shb_hardware", 3: "shb_os", 4: "shb_userappl"},
    "IDB": {2: "if_name", 3: "if_description", 4: "if_IPv4addr", 5: "if_IPv6addr", 6: "if_MACaddr",
            7: "if_EUIaddr", 8: "if_speed", 9: "if_tsresol", 10: "if_tzone", 11: "if_filter",
            12: "if_os", 13: "if_fcslen", 14: "if_tsoffset", 15: "if_hardware"},
    "EPB": {2: "epb_flags", 3: "epb_hash", 4: "epb_dropcount", 5: "epb_packetid", 6: "epb_queue", 7: "epb_verdict"},
    "ISB": {2: "isb_starttime", 3: "isb_endtime", 4: "isb_ifrecv", 5: "isb_ifdrop", 6: "isb_filteraccept",
            7: "isb_osdrop", 8: "isb_usrdeliv"},
    "NRB": {2: "ns_dnsname", 3: "ns_dnsIP4addr", 4: "ns_dnsIP6addr"},
}
SECRET_TYPES = {0x544C534B: "TLS key log", 0x57474B4C: "WireGuard key log", 0x5353484B: "SSH key log",
                0x5A4E574B: "ZigBee NWK key", 0x5A415053: "ZigBee APS key"}


def read_options(data, endian, kind):
    out, off = [], 0
    names = {**OPT_NAMES["common"], **OPT_NAMES.get(kind, {})}
    while off + 4 <= len(data):
        code, length = struct.unpack_from(endian + "HH", data, off)
        if code == 0:
            break
        out.append((names.get(code, f"option {code}"), data[off + 4:off + 4 + length]))
        off += 4 + length + (-length % 4)
    return out


def show_option(kind, name, value, endian, resol):
    if name in ("comment", "shb_hardware", "shb_os", "shb_userappl", "if_name", "if_description", "if_os",
                "if_hardware", "ns_dnsname"):
        return value.decode("utf-8", "replace")
    if name == "if_IPv4addr":
        return f"{ipaddress.IPv4Address(value[:4])} / {ipaddress.IPv4Address(value[4:8])}"
    if name == "if_MACaddr":
        return ":".join(f"{b:02x}" for b in value)
    if name == "if_tsresol":
        v = value[0]
        return f"10^-{v} s" if not v & 0x80 else f"2^-{v & 0x7F} s"
    if name == "if_filter":
        return ("libpcap filter: " if value[0] == 0 else f"filter type {value[0]}: ") + value[1:].decode(errors="replace")
    if name == "epb_flags":
        f = struct.unpack(endian + "I", value)[0]
        return {0: "direction not given", 1: "inbound", 2: "outbound"}[f & 3] + f" (0x{f:08x})"
    if name in ("isb_starttime", "isb_endtime"):
        hi, lo = struct.unpack(endian + "II", value)
        return fmt_time((hi << 32) | lo, resol)
    if name in ("isb_ifrecv", "isb_ifdrop", "isb_filteraccept", "isb_osdrop", "isb_usrdeliv", "epb_dropcount"):
        return str(struct.unpack(endian + "Q", value)[0])
    return value.hex(" ")


def fmt_time(units, resol):
    secs, frac = divmod(units, 10 ** resol)
    t = dt.datetime.fromtimestamp(secs, dt.timezone.utc)
    return f"{t:%Y-%m-%d %H:%M:%S}.{frac:0{resol}d} UTC"


def main():
    ap = argparse.ArgumentParser(description="Decode every block and option in a pcapng file.")
    ap.add_argument("file", nargs="?", default=os.path.join(HERE, "..", "bench3-ticket4471.pcapng"))
    ap.add_argument("--packets", action="store_true", help="List each Enhanced Packet Block.")
    a = ap.parse_args()
    data = open(a.file, "rb").read()
    endian = "<" if data[8:12] == b"\x4d\x3c\x2b\x1a" else ">"
    ifaces, off, npkts = [], 0, {}

    while off + 12 <= len(data):
        btype, blen = struct.unpack_from(endian + "II", data, off)
        body = data[off + 8:off + blen - 4]
        if btype == 0x0A0D0D0A:
            _, major, minor, seclen = struct.unpack_from(endian + "IHHq", body)
            print(f"[{off:#06x}] Section Header Block: pcapng {major}.{minor}, section length {seclen}")
            for name, v in read_options(body[16:], endian, "SHB"):
                print(f"         {name}: {show_option('SHB', name, v, endian, 6)}")
        elif btype == 1:
            link, _, snap = struct.unpack_from(endian + "HHI", body)
            opts = read_options(body[8:], endian, "IDB")
            resol = next((v[0] for n, v in opts if n == "if_tsresol"), 6)
            ifaces.append(resol)
            print(f"[{off:#06x}] Interface Description Block #{len(ifaces) - 1}: "
                  f"{LINKTYPES.get(link, f'link type {link}')}, snaplen {snap}")
            for name, v in opts:
                print(f"         {name}: {show_option('IDB', name, v, endian, resol)}")
        elif btype == 0x0A:
            stype, slen = struct.unpack_from(endian + "II", body)
            secret = body[8:8 + slen]
            print(f"[{off:#06x}] Decryption Secrets Block: {SECRET_TYPES.get(stype, hex(stype))}, {slen} bytes")
            for line in secret.decode(errors="replace").splitlines():
                print(f"         {line[:100]}{'...' if len(line) > 100 else ''}")
        elif btype == 4:
            print(f"[{off:#06x}] Name Resolution Block:")
            p = 0
            while True:
                rtype, rlen = struct.unpack_from(endian + "HH", body, p)
                if rtype == 0:
                    break
                val = body[p + 4:p + 4 + rlen]
                if rtype == 1:
                    names = [n.decode() for n in val[4:].split(b"\x00") if n]
                    print(f"         {ipaddress.IPv4Address(val[:4])} = {', '.join(names)}")
                p += 4 + rlen + (-rlen % 4)
        elif btype == 6:
            iface, hi, lo, caplen, origlen = struct.unpack_from(endian + "IIIII", body)
            npkts[iface] = npkts.get(iface, 0) + 1
            opts = read_options(body[20 + caplen + (-caplen % 4):], endian, "EPB")
            if a.packets or opts:
                extra = "; ".join(f"{n}: {show_option('EPB', n, v, endian, 0)}" for n, v in opts)
                print(f"[{off:#06x}] Enhanced Packet Block: interface {iface}, "
                      f"{fmt_time((hi << 32) | lo, ifaces[iface])}, {caplen} bytes" + (f"\n         {extra}" if extra else ""))
        elif btype == 5:
            iface, hi, lo = struct.unpack_from(endian + "III", body)
            print(f"[{off:#06x}] Interface Statistics Block for interface {iface}:")
            for name, v in read_options(body[12:], endian, "ISB"):
                print(f"         {name}: {show_option('ISB', name, v, endian, ifaces[iface])}")
        else:
            print(f"[{off:#06x}] block type {btype:#010x}, {blen} bytes")
        off += blen

    print(f"\nPackets per interface: {npkts}")


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        raise SystemExit(0)
