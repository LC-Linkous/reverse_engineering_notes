"""
Build ../bench3-ticket4471.pcapng, writing every pcapng block by hand so
each feature of the format is there on purpose:

  Section Header Block     hardware, OS, and capture program; a capture comment
  Interface Description x2 eth0 (Ethernet, microseconds) and tun0 (raw IP,
                           nanoseconds), each with a name, description,
                           address, capture filter, and OS
  Decryption Secrets Block the TLS key log, so Wireshark decrypts the HTTPS
  Name Resolution Block    hostnames the capturing machine had resolved
  Enhanced Packet Blocks   packets from both interfaces, some with comments,
                           tun0's with inbound/outbound flags
  Interface Statistics x2  packets received and dropped per interface

The HTTPS session comes from source/tls_raw.pcap and source/tls_keylog.txt
(made by capture_tls.py): real TLS 1.3, moved onto realistic addresses.
Everything else is generated here.

    python make_pcapng.py
"""

import os
import struct
import datetime as dt

from scapy.all import DNS, DNSQR, DNSRR, ICMP, IP, TCP, UDP, Ether, Raw, rdpcap

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "source")
OUT = os.path.join(HERE, "..", "bench3-ticket4471.pcapng")

START = 0.0  # times below are offsets in seconds from START_EPOCH
START_EPOCH = int(dt.datetime(2025, 11, 20, 14, 5, 12, tzinfo=dt.timezone.utc).timestamp())

CAMERA_IP, CAMERA_MAC = "192.168.50.23", "02:00:5e:10:04:17"
GATEWAY_IP, GATEWAY_MAC = "192.168.50.1", "02:00:5e:10:00:01"
CLOUD_IP = "203.0.113.50"
LAPTOP_ETH_IP = "192.168.50.5"
LAPTOP_VPN_IP, VPN_DNS, FILES_IP = "10.8.0.6", "10.8.0.1", "10.20.0.15"

LINKTYPE_ETHERNET, LINKTYPE_RAW = 1, 101
MSS = 1448


# --- pcapng block writer ----------------------------------------------------

def pad4(b):
    return b + b"\x00" * (-len(b) % 4)


def opt(code, value):
    if isinstance(value, str):
        value = value.encode("utf-8")
    return struct.pack("<HH", code, len(value)) + pad4(value)


def options(*opts):
    return b"".join(opts) + struct.pack("<HH", 0, 0) if opts else b""


def block(btype, body):
    total = 12 + len(body)
    return struct.pack("<II", btype, total) + body + struct.pack("<I", total)


def shb(*opts):
    return block(0x0A0D0D0A, struct.pack("<IHHq", 0x1A2B3C4D, 1, 0, -1) + options(*opts))


def idb(linktype, *opts):
    return block(1, struct.pack("<HHI", linktype, 0, 262144) + options(*opts))


def ts_units(t, resol_exp):
    """t is an offset in seconds from START_EPOCH. Whole seconds and the
    fraction are scaled separately, so nanosecond values stay exact."""
    v = START_EPOCH * 10 ** resol_exp + round(t * 10 ** resol_exp)
    return v >> 32, v & 0xFFFFFFFF


def epb(iface, t, resol_exp, data, *opts):
    hi, lo = ts_units(t, resol_exp)
    return block(6, struct.pack("<IIIII", iface, hi, lo, len(data), len(data)) + pad4(data) + options(*opts))


def nrb(records, *opts):
    body = b""
    for ip, names in records:
        value = bytes(int(x) for x in ip.split(".")) + b"".join(n.encode() + b"\x00" for n in names)
        body += struct.pack("<HH", 1, len(value)) + pad4(value)
    body += struct.pack("<HH", 0, 0)
    return block(4, body + options(*opts))


def isb(iface, t, resol_exp, start, end, recv, drop):
    hi, lo = ts_units(t, resol_exp)
    sh, sl = ts_units(start, resol_exp)
    eh, el = ts_units(end, resol_exp)
    return block(5, struct.pack("<III", iface, hi, lo) + options(
        opt(2, struct.pack("<II", sh, sl)), opt(3, struct.pack("<II", eh, el)),
        opt(4, struct.pack("<Q", recv)), opt(5, struct.pack("<Q", drop))))


def dsb(secrets_type, data):
    return block(0x0A, struct.pack("<II", secrets_type, len(data)) + pad4(data))


# --- packets ----------------------------------------------------------------

def eth(src_mac, dst_mac, pkt):
    return Ether(src=src_mac, dst=dst_mac) / pkt


def raw_bytes(p):
    """Serialize with fresh checksums and lengths."""
    for layer in (IP, TCP, UDP, ICMP):
        if layer in p:
            for f in ("chksum", "len"):
                if f in p[layer].fields:
                    del p[layer].fields[f]
    return bytes(p)


def tls_session(t0):
    """The recorded TLS exchange, moved onto the camera and cloud addresses.

    Loopback frames can be bigger than Ethernet allows, so payloads over one
    MSS are split into ordinary-sized segments (TCP sequence numbers count
    bytes, so the peer's ACKs stay valid).
    """
    pkts = rdpcap(os.path.join(SRC, "tls_raw.pcap"))
    base = float(pkts[0].time)
    client_port = pkts[0][TCP].sport
    out = []
    for p in pkts:
        t = t0 + (float(p.time) - base)
        tcp = p[TCP]
        from_camera = tcp.sport == client_port
        payload = bytes(tcp.payload)
        opts = [(k, (MSS + 12) if k == "MSS" else v) for k, v in tcp.options]
        chunks = [payload[i:i + MSS] for i in range(0, len(payload), MSS)] or [b""]
        seq = tcp.seq
        for i, chunk in enumerate(chunks):
            flags = tcp.flags
            if len(chunks) > 1 and i < len(chunks) - 1:
                flags = flags & ~0x08 | 0x10  # PSH only on the last piece
            ip = IP(src=CAMERA_IP if from_camera else CLOUD_IP,
                    dst=CLOUD_IP if from_camera else CAMERA_IP,
                    ttl=64 if from_camera else 52, id=(p[IP].id + i) & 0xFFFF, flags="DF")
            seg = TCP(sport=tcp.sport if from_camera else 443, dport=443 if from_camera else tcp.dport,
                      seq=seq, ack=tcp.ack, flags=flags, window=tcp.window, options=opts)
            frame = eth(CAMERA_MAC if from_camera else GATEWAY_MAC,
                        GATEWAY_MAC if from_camera else CAMERA_MAC,
                        ip / seg / Raw(chunk) if chunk else ip / seg)
            out.append((t + i * 0.000012, raw_bytes(frame), payload))
            seq = (seq + len(chunk)) & 0xFFFFFFFF
    return out


def dns_pair(t, client, client_mac, server, server_mac, sport, txid, name, answer, l2=True):
    q = IP(src=client, dst=server, ttl=64) / UDP(sport=sport, dport=53) / DNS(id=txid, rd=1, qd=DNSQR(qname=name))
    r = (IP(src=server, dst=client, ttl=64) / UDP(sport=53, dport=sport) /
         DNS(id=txid, qr=1, aa=0, rd=1, ra=1, qd=DNSQR(qname=name), an=DNSRR(rrname=name, ttl=300, rdata=answer)))
    if l2:
        q, r = eth(client_mac, server_mac, q), eth(server_mac, client_mac, r)
    return [(t, raw_bytes(q)), (t + 0.0183, raw_bytes(r))]


def vpn_http(t):
    """Laptop fetches the ticket notes from the lab file server over the VPN."""
    notes = (
        "Ticket #4471  ExampleCam200 camera, bench 3 (serial EC2-78578)\n"
        "Symptom: camera boots, gets an address, but never shows up in the cloud portal.\n"
        "Since: around 2025-11-03.\n"
        "Vendor support: 'check what the camera actually sends during registration'.\n"
        "Plan: mirror the bench switch port to my laptop, capture a reboot.\n"
    ).encode()
    c, s, cp = LAPTOP_VPN_IP, FILES_IP, 51544
    cs, ss = 0x2B9D1E40, 0x91C04A17
    req = (b"GET /tickets/4471/notes.txt HTTP/1.1\r\nHost: files.lab.internal\r\n"
           b"User-Agent: curl/8.9.1\r\nAccept: */*\r\n\r\n")
    resp = (b"HTTP/1.1 200 OK\r\nServer: nginx\r\nContent-Type: text/plain; charset=utf-8\r\n"
            b"Content-Length: " + str(len(notes)).encode() + b"\r\n\r\n" + notes)
    seq = [
        (0.0, "out", IP(src=c, dst=s) / TCP(sport=cp, dport=80, flags="S", seq=cs, window=64240,
                                            options=[("MSS", 1380), ("NOP", None), ("WScale", 8), ("NOP", None), ("NOP", None), ("SAckOK", b"")])),
        (0.0241, "in", IP(src=s, dst=c) / TCP(sport=80, dport=cp, flags="SA", seq=ss, ack=cs + 1, window=65535,
                                              options=[("MSS", 1380), ("NOP", None), ("NOP", None), ("SAckOK", b""), ("NOP", None), ("WScale", 7)])),
        (0.0243, "out", IP(src=c, dst=s) / TCP(sport=cp, dport=80, flags="A", seq=cs + 1, ack=ss + 1, window=1026)),
        (0.0245, "out", IP(src=c, dst=s) / TCP(sport=cp, dport=80, flags="PA", seq=cs + 1, ack=ss + 1, window=1026) / Raw(req)),
        (0.0498, "in", IP(src=s, dst=c) / TCP(sport=80, dport=cp, flags="PA", seq=ss + 1, ack=cs + 1 + len(req), window=509) / Raw(resp)),
        (0.0500, "out", IP(src=c, dst=s) / TCP(sport=cp, dport=80, flags="A", seq=cs + 1 + len(req), ack=ss + 1 + len(resp), window=1024)),
        (0.0512, "out", IP(src=c, dst=s) / TCP(sport=cp, dport=80, flags="FA", seq=cs + 1 + len(req), ack=ss + 1 + len(resp), window=1024)),
        (0.0739, "in", IP(src=s, dst=c) / TCP(sport=80, dport=cp, flags="FA", seq=ss + 1 + len(resp), ack=cs + 2 + len(req), window=509)),
        (0.0741, "out", IP(src=c, dst=s) / TCP(sport=cp, dport=80, flags="A", seq=cs + 2 + len(req), ack=ss + 2 + len(resp), window=1024)),
    ]
    return [(t + dtime, d, raw_bytes(p)) for dtime, d, p in seq]


# --- assemble ---------------------------------------------------------------

def main():
    # Comment lines in a key log are ignored by Wireshark; drop them so the
    # file doesn't say what generated the keys.
    keylog = b"".join(l for l in open(os.path.join(SRC, "tls_keylog.txt"), "rb").readlines()
                      if not l.startswith(b"#"))
    USEC, NSEC = 6, 9  # timestamp resolution exponents per interface

    eth0, tun0 = [], []  # (time, bytes, comment or None) / (time, direction, bytes, comment)

    # tun0: look up the file server and read the ticket notes over the VPN.
    t = START + 1.204
    for i, (tt, b) in enumerate(dns_pair(t, LAPTOP_VPN_IP, None, VPN_DNS, None, 61003, 0x3C1A,
                                         "files.lab.internal", FILES_IP, l2=False)):
        tun0.append((tt, "out" if i == 0 else "in", b, None))
    for tt, d, b in vpn_http(t + 0.031):
        tun0.append((tt, d, b, None))
    tun0[5] = tun0[5][:3] + ("Ticket notes from the file server",)

    # eth0 (mirror port): the camera resolves the cloud host and registers.
    t = START + 9.871
    for tt, b in dns_pair(t, CAMERA_IP, CAMERA_MAC, GATEWAY_IP, GATEWAY_MAC, 40213, 0x7A11,
                          "cloud.examplecam.example", CLOUD_IP):
        eth0.append((tt, b, None))
    eth0[0] = eth0[0][:2] + ("Camera reboot finished ~2 s before this. First thing it does is look up the cloud.",)

    tls = tls_session(t + 0.0412)
    first_hello = True
    for tt, b, payload in tls:
        note = None
        if first_hello and payload[:1] == b"\x16":
            note = ("Registration attempt. Vendor's debug firmware logs its TLS keys; I merged "
                    "them in with editcap --inject-secrets, so this decrypts.")
            first_hello = False
        eth0.append((tt, b, note))

    # A ping from the laptop's VPN side, for a little more tun0 traffic.
    t = START + 14.3
    for i in range(3):
        rq = IP(src=LAPTOP_VPN_IP, dst=FILES_IP) / ICMP(type=8, id=0x0001, seq=i + 1) / Raw(b"abcdefghijklmnopqrstuvwabcdefghi")
        rp = IP(src=FILES_IP, dst=LAPTOP_VPN_IP, ttl=62) / ICMP(type=0, id=0x0001, seq=i + 1) / Raw(b"abcdefghijklmnopqrstuvwabcdefghi")
        tun0.append((t + i, "out", raw_bytes(rq), None))
        tun0.append((t + i + 0.0238, "in", raw_bytes(rp), None))

    # Merge both interfaces in time order.
    events = [(tt, 0, b, None, c) for tt, b, c in eth0] + [(tt, 1, b, d, c) for tt, d, b, c in tun0]
    events.sort(key=lambda e: e[0])
    end = events[-1][0] + 0.5

    out = bytearray()
    out += shb(
        opt(1, "Ticket #4471 - ExampleCam200 at bench 3 won't register with the cloud. "
               "eth0 = mirror of the bench switch port, tun0 = my VPN. -jlee"),
        opt(2, "Intel(R) Core(TM) i7-8665U CPU @ 1.90GHz (with SSE4.2)"),
        opt(3, "64-bit Windows 11 (23H2), build 22631"),
        opt(4, "Dumpcap (Wireshark) 4.2.6"),
    )
    out += idb(LINKTYPE_ETHERNET,
               opt(2, r"\Device\NPF_{6B1E2A90-4C7D-4F3B-9E21-0D8C55A7B3F4}"),
               opt(3, "Ethernet 2 (Intel(R) Ethernet Connection (7) I219-LM)"),
               opt(4, bytes([192, 168, 50, 5, 255, 255, 255, 0])),
               opt(6, bytes.fromhex("8c164557a3e1")),
               opt(9, bytes([USEC])),
               opt(11, b"\x00" + b"not port 3389"),
               opt(12, "64-bit Windows 11 (23H2), build 22631"))
    out += idb(LINKTYPE_RAW,
               opt(2, r"\Device\NPF_{C2D9F7A1-1B3E-4A65-8D0F-77E2B1C9A410}"),
               opt(3, "lab-vpn (WireGuard Tunnel)"),
               opt(4, bytes([10, 8, 0, 6, 255, 255, 255, 0])),
               opt(9, bytes([NSEC])),
               opt(12, "64-bit Windows 11 (23H2), build 22631"))
    out += dsb(0x544C534B, keylog)  # 'TLSK': a TLS key log, in NSS key log format
    out += nrb([(CLOUD_IP, ["cloud.examplecam.example"]),
                (FILES_IP, ["files.lab.internal"]),
                (CAMERA_IP, ["ec200-bench3.lab.internal"]),
                (GATEWAY_IP, ["sw-bench.lab.internal"])])

    counts = {0: 0, 1: 0}
    for tt, iface, b, direction, comment in events:
        opts = []
        if comment:
            opts.append(opt(1, comment))
        if direction:
            opts.append(opt(2, struct.pack("<I", 0b01 if direction == "in" else 0b10)))
        out += epb(iface, tt, USEC if iface == 0 else NSEC, b, *opts)
        counts[iface] += 1

    out += isb(0, end, USEC, START, end, counts[0], 0)
    out += isb(1, end, NSEC, START, end, counts[1] + 2, 2)

    with open(OUT, "wb") as f:
        f.write(out)
    print(f"Wrote {os.path.normpath(OUT)}: {len(out)} bytes, {counts[0]} packets on eth0, {counts[1]} on tun0")


if __name__ == "__main__":
    main()
