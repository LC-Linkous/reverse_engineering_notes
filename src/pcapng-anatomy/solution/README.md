# Solution and Instructor Notes

Spoilers for [the exercise](../README.md).

| File | Purpose |
| --- | --- |
| `pcapng_dump.py` | Decodes every block and option in the file (`--packets` lists every packet too) |
| `make_pcapng.py` | Builds `../bench3-ticket4471.pcapng`, block by block |
| `capture_tls.py` | Records the real TLS 1.3 session the file uses (Linux, root) |
| `source/` | That recording and its key log |

## The file's blocks

From `python pcapng_dump.py`:

| Block | What it holds |
| --- | --- |
| Section Header | Capture comment; hardware `Intel(R) Core(TM) i7-8665U CPU @ 1.90GHz`; OS `64-bit Windows 11 (23H2), build 22631`; application `Dumpcap (Wireshark) 4.2.6` |
| Interface 0 | `eth0`: Ethernet, microseconds, `\Device\NPF_{6B1E…}`, "Ethernet 2 (Intel(R) Ethernet Connection (7) I219-LM)", 192.168.50.5/24, MAC `8c:16:45:57:a3:e1`, filter `not port 3389` |
| Interface 1 | `tun0`: Raw IP, nanoseconds, "lab-vpn (WireGuard Tunnel)", 10.8.0.6/24 |
| Decryption Secrets | A TLS key log (NSS key log format) for the camera's session |
| Name Resolution | 203.0.113.50 = cloud.examplecam.example, 10.20.0.15 = files.lab.internal, 192.168.50.23 = ec200-bench3.lab.internal, 192.168.50.1 = sw-bench.lab.internal |
| 38 Enhanced Packets | 21 on interface 0, 17 on interface 1 (with direction flags); three have comments |
| 2 Interface Statistics | Interface 0: 21 received, 0 dropped. Interface 1: 19 received, **2 dropped** |

## Answers

1. A Windows 11 (23H2) laptop with an Intel i7-8665U, capturing with Dumpcap
   (Wireshark 4.2.6). The capture comment says it was "-jlee", working ticket
   #4471: the ExampleCam200 at bench 3 won't register with the cloud. eth0 is a
   mirror of the bench switch port, tun0 is their VPN.
2. Two. eth0: Ethernet, microsecond timestamps, 192.168.50.5/24, the
   Intel I219-LM network chip. tun0: raw IP, **nanosecond** timestamps,
   10.8.0.6/24, a WireGuard tunnel. Both are named with Windows Npcap
   device paths (`\Device\NPF_{GUID}`). The MAC prefix `8C:16:45` is LCFC
   (HeFei) Electronics, which builds Lenovo laptops; with the i7-8665U (a
   2019 business-laptop CPU) and the I219-LM, it's most likely a ThinkPad.
   The laptop's MAC appears only in the metadata: on a mirror port, it's
   listening, not sending.
3. `not port 3389`: Remote Desktop (RDP). The technician kept their own RDP
   session out of the capture, which suggests they were working on the
   laptop remotely.
4. tun0 received 19 packets and dropped 2; 17 are in the file. Anything
   built on "this never happened" (a missing reply, a missing request) is
   weaker when packets were dropped.
5. Packets 1–11 and 33–38 (the DNS lookup and HTTP fetch of the ticket notes
   from `files.lab.internal`, and a ping) are on tun0; the camera's DNS and
   HTTPS are on eth0. A tunnel interface carries IP packets directly, so its
   link type is Raw IP: there's no Ethernet header because there was never
   an Ethernet frame.
6. Whether the capturing machine sent or received each packet. On a mirror
   port, the laptop is a bystander, so direction doesn't apply; on its own
   VPN, it separates the laptop's traffic from replies even when addresses
   are rewritten, tunneled, or ambiguous.
7. The **Name Resolution Block**: the capturing machine wrote down the names
   it had resolved, and Wireshark uses them (with Resolve Network Addresses
   on). Internal hostnames leak this way even when no DNS packets do.
8. A `POST /api/v1/register` with JSON:
   `{"serial":"EC2-78578","model":"ExampleCam200","firmware":"1.4.2","api_key":"ECK-EXAMPLE-4f2a9c7e1d8b6035"}`.
   The cloud answers `401 Unauthorized`:
   `{"error":"api_key_revoked","detail":"This key was revoked on 2025-11-03. Re-provision the device."}`.
   That's the ticket: the camera's API key was revoked (the ticket notes say
   the problem started "around 2025-11-03"). The serial number and the API
   key are the ones in the [firmware-carving](../../firmware-carving/) image:
   the key is the same in every camera's firmware, which is probably why it
   was revoked.
9. Without keys, the session is TLS 1.3 to 203.0.113.50:443. The ClientHello
   is in the clear, including the server name (SNI) `cloud.examplecam.example`;
   the certificate is encrypted in TLS 1.3. The sizes and timing of the
   records are still there: a small request, a small reply, and the server
   closing the connection right away.
10. The technician's initials and ticket number (capture comment); the laptop's
    CPU, OS version, network chip, MAC address, and IP addresses (Section
    Header and Interface blocks); the VPN subnet and an internal file server;
    internal hostnames (Name Resolution Block); their use of RDP (capture
    filter); the TLS keys (Decryption Secrets Block), which decrypt the
    API key; and the packet comments. Before sharing: `editcap
    --discard-capture-comment --discard-packet-comments
    --discard-all-secrets`, then remove the name resolution and interface
    details, and anonymize addresses, with a tool built for it (TraceWrangler,
    for example), or share only the packets that matter, as pcap.
11. pcap has one link type per file, in its header; this file has two
    (Ethernet and Raw IP), so `editcap` refuses. `-T ether` writes a pcap
    labeled Ethernet anyway, and the VPN packets are now read as Ethernet
    frames: their IP header bytes become nonsense MAC addresses. The comments,
    interfaces' details, name resolution, statistics, and keys are all gone;
    pcap has no place for them.
12. The block type `0A 0D 0D 0A`, the length, then the byte-order magic
    `4D 3C 2B 1A` (that is, `0x1A2B3C4D` read little-endian), major version 1,
    minor 0, and a section length of -1 (`FF … FF`, "not given"). Then the
    options: each is a 2-byte code (1 = comment, 2 = hardware, 3 = OS,
    4 = application), a 2-byte length, and the value, padded with zeros to a
    multiple of 4 bytes, ending with code 0, length 0.

## Rebuilding

```
sudo python capture_tls.py      # only to record a new TLS session (Linux)
python make_pcapng.py           # builds the file from source/; needs scapy
```

`make_pcapng.py` writes every block itself, so each part of the format is
there on purpose. To change the story (the comment, the technician, the
laptop), edit the `shb(...)` and `idb(...)` calls in `main()`.

## What was tested

The file was read with Wireshark 4.2.2's `capinfos`, `tshark` (decryption,
the fields above, name resolution with `-N n`, comment filters), and
`editcap` (the conversions and `--discard-all-secrets`). The Wireshark GUI
steps (Capture File Properties, columns, View menu) haven't been run here.
