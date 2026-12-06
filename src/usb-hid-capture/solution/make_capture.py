"""
Build ../bench-pc-usb.pcapng: about a minute of USB traffic on a Windows lab
PC, captured with USBPcap on the root hub the keyboard and mouse use.
Plain Python, no packages needed.

Link type 249 (LINKTYPE_USBPCAP): each packet starts with USBPcap's
27-byte header (28 for control transfers, which add a stage byte), then
the data.

What happens:
   0 s   USBPcap records the descriptors of the devices already plugged in:
         device 2, a mouse; device 3, the "BenchKeys K100" keyboard
   2-6 s the mouse moves
   5 s   someone types an ssh command, then the password (with a typo and
         backspaces, and some keys overlapping), then "uptime"
  31 s   the mouse moves again
  38 s   device 4 is plugged in: it says it's a "USB Flash Drive", but its
         interface is a boot keyboard. The host sets it up and sets its LEDs.
  40 s   device 4 presses Win+R, then "types" a PowerShell command at about
         60 characters per second, and Enter. The command is harmless: it
         writes one line to a text file in %TEMP%.
  46 s   the person types "exit"

USB IDs use VID 0x1209 (pid.codes), PIDs 0x0007 and 0x0008, from the range
pid.codes sets aside for testing; the mouse uses PID 0x0006.

    python make_capture.py
"""

import datetime as dt
import os
import random
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "bench-pc-usb.pcapng")
START = dt.datetime(2025, 11, 24, 15, 2, 7, tzinfo=dt.timezone.utc).timestamp()
LINKTYPE_USBPCAP = 249
BUS = 1

rng = random.Random(1209)
irp_counter = [0xFFFFA30F1C2E4010]

URB_FUNCTION_CONTROL_TRANSFER = 0x0008
URB_FUNCTION_BULK_OR_INTERRUPT_TRANSFER = 0x0009
URB_FUNCTION_GET_DESCRIPTOR_FROM_DEVICE = 0x000B
URB_FUNCTION_CLASS_INTERFACE = 0x001B
URB_FUNCTION_SELECT_CONFIGURATION = 0x0000
XFER_INTERRUPT, XFER_CONTROL = 1, 2
STAGE_SETUP, STAGE_DATA, STAGE_COMPLETE = 0, 1, 3

packets = []      # (time, bytes)


def next_irp():
    irp_counter[0] += 0x10 * rng.randint(1, 40)
    return irp_counter[0]


def usbpcap(t, irp, function, info, device, endpoint, transfer, data, stage=None):
    hdr_len = 27 if stage is None else 28
    hdr = struct.pack("<HQIHBHHBBI", hdr_len, irp, 0, function, info, BUS, device, endpoint, transfer, len(data))
    if stage is not None:
        hdr += bytes([stage])
    packets.append((t, hdr + data))


# --- descriptors ------------------------------------------------------------

def string_desc(s):
    b = s.encode("utf-16-le")
    return bytes([len(b) + 2, 3]) + b


def device_desc(vid, pid, bcd=0x0100):
    return struct.pack("<BBHBBBBHHHBBBB", 18, 1, 0x0200, 0, 0, 0, 8, vid, pid, bcd, 1, 2, 3, 1)


KEYBOARD_REPORT = bytes.fromhex(       # the standard boot keyboard report descriptor (HID spec, appendix B)
    "05010906a101050719e029e71500250175019508810295017508810195057501"
    "050819012905910295017503910195067508150025650507190029658100c0")
MOUSE_REPORT = bytes.fromhex(
    "05010902a1010901a1000509190129031500250195037501810295017505810105"
    "010930093109381581257f750895038106c0c0")


def config_desc(protocol, report_len, max_packet, interval, power_ma=100):
    interface = struct.pack("<BBBBBBBBB", 9, 4, 0, 0, 1, 3, 1, protocol, 0)
    hid = struct.pack("<BBHBBBH", 9, 0x21, 0x0111, 0, 1, 0x22, report_len)
    endpoint = struct.pack("<BBBBHB", 7, 5, 0x81, 3, max_packet, interval)
    body = interface + hid + endpoint
    return struct.pack("<BBHBBBBB", 9, 2, 9 + len(body), 1, 1, 0, 0xA0, power_ma // 2) + body


DEVICES = {
    2: dict(vid=0x1209, pid=0x0006, strings=["BenchLab", "BenchPoint M20", "M20-004417"],
            protocol=2, report=MOUSE_REPORT, max_packet=4, interval=10),
    3: dict(vid=0x1209, pid=0x0007, strings=["BenchLab", "BenchKeys K100", "K100-019283"],
            protocol=1, report=KEYBOARD_REPORT, max_packet=8, interval=10),
    4: dict(vid=0x1209, pid=0x0008, strings=["Generic", "USB Flash Drive", "0000000000001"],
            protocol=1, report=KEYBOARD_REPORT, max_packet=8, interval=1, bcd=0x0100),
}


def control_in(t, device, setup, response, function=URB_FUNCTION_GET_DESCRIPTOR_FROM_DEVICE):
    irp = next_irp()
    usbpcap(t, irp, function, 0, device, 0x80, XFER_CONTROL, setup, STAGE_SETUP)
    usbpcap(t + 0.000150 + rng.uniform(0, 0.0003), irp, function, 1, device, 0x80, XFER_CONTROL,
            response, STAGE_COMPLETE)


def control_out(t, device, setup, data=b"", function=URB_FUNCTION_CONTROL_TRANSFER):
    irp = next_irp()
    usbpcap(t, irp, function, 0, device, 0x00, XFER_CONTROL, setup, STAGE_SETUP)
    if data:
        usbpcap(t, irp, function, 0, device, 0x00, XFER_CONTROL, data, STAGE_DATA)
    usbpcap(t + 0.000200 + rng.uniform(0, 0.0003), irp, function, 1, device, 0x00, XFER_CONTROL,
            b"", STAGE_COMPLETE)


def get_descriptor(dtype, index, length, lang=0):
    return struct.pack("<BBHHH", 0x80, 6, (dtype << 8) | index, lang, length)


def enumerate_device(t, dev, set_up=True):
    d = DEVICES[dev]
    dd = device_desc(d["vid"], d["pid"], d.get("bcd", 0x0100))
    cfg = config_desc(d["protocol"], len(d["report"]), d["max_packet"], d["interval"])
    steps = [
        (get_descriptor(1, 0, 18), dd),
        (get_descriptor(2, 0, 9), cfg[:9]),
        (get_descriptor(2, 0, len(cfg)), cfg),
        (get_descriptor(3, 0, 255), bytes([4, 3, 0x09, 0x04])),
    ]
    for i, s in enumerate(d["strings"], start=1):
        steps.append((get_descriptor(3, i, 255, 0x0409), string_desc(s)))
    for setup, resp in steps:
        control_in(t, dev, setup, resp)
        t += 0.0012 + rng.uniform(0, 0.0008)
    if set_up:
        control_out(t, dev, struct.pack("<BBHHH", 0x00, 9, 1, 0, 0), function=URB_FUNCTION_SELECT_CONFIGURATION)
        t += 0.003
        control_out(t, dev, struct.pack("<BBHHH", 0x21, 0x0A, 0, 0, 0), function=URB_FUNCTION_CLASS_INTERFACE)  # SET_IDLE
        t += 0.002
        control_in(t, dev, struct.pack("<BBHHH", 0x81, 6, 0x2200, 0, len(d["report"])), d["report"])
        t += 0.004
        if d["protocol"] == 1:                                    # keyboards: set the LEDs (Num Lock on)
            control_out(t, dev, struct.pack("<BBHHH", 0x21, 0x09, 0x0200, 0, 1), b"\x01",
                        function=URB_FUNCTION_CLASS_INTERFACE)
            t += 0.002
    return t


# --- interrupt reports ------------------------------------------------------

pending = {}     # device -> irp of the outstanding interrupt IN request


def arm(t, dev):
    irp = next_irp()
    pending[dev] = irp
    usbpcap(t, irp, URB_FUNCTION_BULK_OR_INTERRUPT_TRANSFER, 0, dev, 0x81, XFER_INTERRUPT, b"")


def report(t, dev, data):
    """The device answers the outstanding request; the host sends a new one."""
    usbpcap(t, pending[dev], URB_FUNCTION_BULK_OR_INTERRUPT_TRANSFER, 1, dev, 0x81, XFER_INTERRUPT, data)
    arm(t + 0.000040, dev)


# HID keyboard usage IDs for US layout: (usage, shift)
KEYS = {}
for i, ch in enumerate("abcdefghijklmnopqrstuvwxyz"):
    KEYS[ch] = (0x04 + i, False)
    KEYS[ch.upper()] = (0x04 + i, True)
for i, ch in enumerate("1234567890"):
    KEYS[ch] = (0x1E + i, False)
    KEYS["!@#$%^&*()"[i]] = (0x1E + i, True)
for ch, u, s in [("\n", 0x28, False), (" ", 0x2C, False), ("-", 0x2D, False), ("_", 0x2D, True),
                 ("=", 0x2E, False), ("+", 0x2E, True), ("[", 0x2F, False), ("{", 0x2F, True),
                 ("]", 0x30, False), ("}", 0x30, True), ("\\", 0x31, False), ("|", 0x31, True),
                 (";", 0x33, False), (":", 0x33, True), ("'", 0x34, False), ('"', 0x34, True),
                 ("`", 0x35, False), ("~", 0x35, True), (",", 0x36, False), ("<", 0x36, True),
                 (".", 0x37, False), (">", 0x37, True), ("/", 0x38, False), ("?", 0x38, True)]:
    KEYS[ch] = (u, s)
BACKSPACE = 0x2A
SHIFT, GUI = 0x02, 0x08


def kb(mod, keys):
    keys = list(keys)[:6]
    return bytes([mod, 0] + keys + [0] * (6 - len(keys)))


def human_type(t, dev, text):
    """Type like a person: 90-260 ms between keys, some rollover (next key down before the last is up)."""
    held = []
    for ch in text:
        if ch == "\b":
            usage, shift = BACKSPACE, False
        else:
            usage, shift = KEYS[ch]
        mod = SHIFT if shift else 0
        overlap = bool(held) and rng.random() < 0.25 and not shift and usage not in held
        if held and not overlap:
            report(t, dev, kb(0, []))
            held = []
            t += rng.uniform(0.03, 0.12)
            if rng.random() < 0.15:
                t += rng.uniform(0.2, 0.6)      # a pause to think, or look at the screen
        held.append(usage)
        report(t, dev, kb(mod, held))
        if overlap:
            t += rng.uniform(0.02, 0.05)
            held = [usage]
            report(t, dev, kb(mod, held))
        t += rng.uniform(0.06, 0.11)
    report(t, dev, kb(0, []))
    return t + 0.05


def injected_type(t, dev, text, period=0.008):
    """Type like a script: press, release, one per polling interval, no variation."""
    for ch in text:
        usage, shift = KEYS[ch]
        report(t, dev, kb(SHIFT if shift else 0, [usage]))
        t += period
        report(t, dev, kb(0, []))
        t += period
    return t


def mouse_move(t, dev, seconds):
    end = t + seconds
    while t < end:
        dx, dy = rng.randint(-12, 12), rng.randint(-6, 9)
        report(t, dev, struct.pack("<Bbbb", 0, dx, dy, 0))
        t += 0.008 + rng.uniform(0, 0.004)
    return t


# --- the minute -------------------------------------------------------------

PAYLOAD = ("powershell -w hidden -c \"'BenchUSB demo: this could have been anything' "
           "| Out-File $env:TEMP\\benchusb.txt\"\n")


def build():
    t = 0.0
    t = enumerate_device(t, 2, set_up=False)       # USBPcap's snapshot of already-connected devices
    t = enumerate_device(t + 0.01, 3, set_up=False)
    arm(t + 0.01, 2)
    arm(t + 0.01, 3)

    mouse_move(2.1, 2, 3.7)
    t = human_type(5.4, 3, "ssh admin@10.0.5.12\n")
    t = human_type(t + 2.3, 3, "Tr0ub4dpr\b\bor&3\n")
    t = human_type(t + 3.1, 3, "uptime\n")
    mouse_move(31.0, 2, 2.4)

    t = enumerate_device(38.204, 4)
    arm(t, 4)
    t += 1.6                                            # wait for Windows to load the driver
    report(t, 4, kb(GUI, [KEYS["r"][0]]))               # Win+R: the Run box
    t += 0.008
    report(t, 4, kb(0, []))
    t += 0.45                                           # wait for it to open
    t = injected_type(t, 4, PAYLOAD)

    human_type(46.2, 3, "exit\n")


# --- pcapng -----------------------------------------------------------------

def pad4(b):
    return b + b"\x00" * (-len(b) % 4)


def opt(code, value):
    value = value.encode() if isinstance(value, str) else value
    return struct.pack("<HH", code, len(value)) + pad4(value)


def block(btype, body):
    n = 12 + len(body)
    return struct.pack("<II", btype, n) + body + struct.pack("<I", n)


def main():
    build()
    packets.sort(key=lambda p: p[0])
    shb = struct.pack("<IHHq", 0x1A2B3C4D, 1, 0, -1) + opt(2, "Intel(R) Core(TM) i5-12500 (with SSE4.2)") \
        + opt(3, "64-bit Windows 11 (23H2), build 22631") \
        + opt(4, "Dumpcap (Wireshark) 4.4.2 (v4.4.2-0-g6f0b45a3a0e3)") + opt(0, b"")
    idb = struct.pack("<HHI", LINKTYPE_USBPCAP, 0, 65535) + opt(2, "\\\\.\\USBPcap1") \
        + opt(3, "USBPcap1") + opt(9, b"\x06") + opt(12, "64-bit Windows 11 (23H2), build 22631") + opt(0, b"")
    blocks = [block(0x0A0D0D0A, shb), block(0x00000001, idb)]
    for t, data in packets:
        ts = int(round((START + t) * 1_000_000))
        epb = struct.pack("<IIIII", 0, ts >> 32, ts & 0xFFFFFFFF, len(data), len(data)) + pad4(data)
        blocks.append(block(0x00000006, epb))
    with open(OUT, "wb") as f:
        f.write(b"".join(blocks))
    print(f"Wrote {os.path.normpath(OUT)}: {len(packets)} packets")


if __name__ == "__main__":
    main()
