"""
Build examplecam200-v1.4.2.bin: a made-up 512 KiB flash image for a
made-up camera, assembled from the same kinds of parts real firmware has.

Needs Linux with: mksquashfs (squashfs-tools), mkimage (u-boot-tools),
dtc (device-tree-compiler), openssl, and Python's Pillow.
    sudo apt install squashfs-tools u-boot-tools device-tree-compiler openssl python3-pil

    python build_image.py                    # writes ../examplecam200-v1.4.2.bin
    python build_image.py --seed 9 -o variant.bin

Flash layout (erase-block aligned; unused space is 0xFF, like erased flash):

    0x00000  header   ECFW header with a partition table (little-endian)
    0x01000  dtb      flattened device tree
    0x02000  kernel   U-Boot uImage, gzip-compressed payload
    0x20000  rootfs   SquashFS (gzip)
    0x60000  splash   PNG boot logo
    0x62000  update   "ECUP" header + encrypted-looking payload
    0x70000  config   key=value settings store ("ECNV")
"""

import argparse
import gzip
import io
import os
import random
import shutil
import struct
import subprocess
import tempfile
import zlib

from PIL import Image, ImageDraw

MODEL = "ExampleCam200"
VERSION = "1.4.2"
BUILD_DATE = "2025-10-14"
EPOCH = "1760400000"  # 2025-10-14, used for every timestamp so builds repeat
FLASH_SIZE = 0x80000

LAYOUT = [  # name, offset, max size
    ("dtb", 0x01000, 0x1000),
    ("kernel", 0x02000, 0x1E000),
    ("rootfs", 0x20000, 0x40000),
    ("splash", 0x60000, 0x2000),
    ("update", 0x62000, 0xE000),
    ("config", 0x70000, 0x10000),
]

DTS = """/dts-v1/;
/ {
    model = "ExampleCam200";
    compatible = "examplecam,ec200";
    #address-cells = <1>;
    #size-cells = <1>;

    chosen {
        bootargs = "console=ttyS0,115200 root=/dev/mtdblock3 rootfstype=squashfs ro";
    };

    memory@80000000 {
        device_type = "memory";
        reg = <0x80000000 0x4000000>;
    };

    flash@0 {
        compatible = "jedec,spi-nor";
        partitions {
            compatible = "fixed-partitions";
            #address-cells = <1>;
            #size-cells = <1>;
            header@0     { label = "header"; reg = <0x00000 0x01000>; };
            dtb@1000     { label = "dtb";    reg = <0x01000 0x01000>; };
            kernel@2000  { label = "kernel"; reg = <0x02000 0x1e000>; };
            rootfs@20000 { label = "rootfs"; reg = <0x20000 0x40000>; read-only; };
            splash@60000 { label = "splash"; reg = <0x60000 0x02000>; };
            update@62000 { label = "update"; reg = <0x62000 0x0e000>; };
            config@70000 { label = "config"; reg = <0x70000 0x10000>; };
        };
    };
};
"""

ROOTFS_FILES = {
    "etc/passwd": (
        "root:x:0:0:root:/root:/bin/sh\n"
        "admin:x:1000:1000:ExampleCam admin:/home/admin:/bin/sh\n"
        "nobody:x:65534:65534:nobody:/nonexistent:/bin/false\n"
    ),
    "etc/banner": f"{MODEL} firmware {VERSION} (build {BUILD_DATE})\n",
    "etc/examplecam/device.conf": (
        "# ExampleCam device settings\n"
        "model=ExampleCam200\n"
        "admin_user=admin\n"
        "admin_pass=examplecam123\n"
        "cloud_url=https://cloud.examplecam.example/api/v1\n"
        "cloud_api_key=ECK-EXAMPLE-4f2a9c7e1d8b6035\n"
        "stream_port=8554\n"
    ),
    "etc/init.d/rcS": (
        "#!/bin/sh\n"
        "mount -t proc proc /proc\n"
        "mount -t sysfs sys /sys\n"
        "hostname ec200\n"
        "/usr/sbin/examplecamd -c /etc/examplecam/device.conf &\n"
        "/usr/sbin/httpd -h /www -p 80 &\n"
        "# TODO: remove before release (factory debug)\n"
        "telnetd -p 2323 -l /bin/sh &\n"
    ),
    "www/index.html": (
        "<!doctype html>\n<html><head><title>ExampleCam200</title></head>\n"
        "<body><h1>ExampleCam200</h1><p>Firmware 1.4.2</p>\n"
        "<form action=\"/cgi-bin/login.cgi\" method=\"post\">\n"
        "<input name=\"user\"> <input name=\"pass\" type=\"password\"> <button>Log in</button>\n"
        "</form></body></html>\n"
    ),
    "www/cgi-bin/status.sh": (
        "#!/bin/sh\necho 'Content-Type: text/plain'\necho\n"
        "cat /etc/banner\nuptime\n"
    ),
    "usr/share/examplecam/VERSION": f"{VERSION}\n",
}


def run(*cmd, **kw):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, **kw)


def build_dtb(tmp):
    src, out = os.path.join(tmp, "ec200.dts"), os.path.join(tmp, "ec200.dtb")
    open(src, "w").write(DTS)
    run("dtc", "-q", "-I", "dts", "-O", "dtb", "-o", out, src)
    return open(out, "rb").read()


def build_kernel(tmp, rng):
    # Not a real kernel: a version banner and some symbol-like text, plus
    # filler standing in for machine code. Enough for strings and gzip to find.
    text = [
        "Linux version 4.19.232-examplecam (builder@ec-build) "
        "(gcc version 9.3.0 (Buildroot 2021.02)) #1 PREEMPT Tue Oct 14 09:12:44 UTC 2025\n",
        "Booting Linux on physical CPU 0x0\n",
        "Kernel command line: console=ttyS0,115200 root=/dev/mtdblock3\n",
    ]
    for i in range(1500):
        text.append(f"ec200_{rng.choice(['isp', 'spi', 'gpio', 'wdt', 'eth'])}_{i:04x}\n")
    payload = "".join(text).encode() + rng.randbytes(40_000)
    raw = os.path.join(tmp, "Image.gz")
    with open(raw, "wb") as f:
        f.write(gzip.compress(payload, compresslevel=9, mtime=int(EPOCH)))
    out = os.path.join(tmp, "uImage")
    run("mkimage", "-A", "arm", "-O", "linux", "-T", "kernel", "-C", "gzip",
        "-a", "0x80008000", "-e", "0x80008000", "-n", f"{MODEL} kernel",
        "-d", raw, out, env={**os.environ, "SOURCE_DATE_EPOCH": EPOCH})
    return open(out, "rb").read()


def build_rootfs(tmp):
    root = os.path.join(tmp, "rootfs")
    for d in ("bin", "dev", "proc", "sys", "tmp", "root", "home/admin", "usr/sbin", "etc/ssl/private", "etc/ssl/certs"):
        os.makedirs(os.path.join(root, d), exist_ok=True)
    for rel, body in ROOTFS_FILES.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w").write(body)
        if rel.endswith((".sh", "rcS")):
            os.chmod(path, 0o755)

    # Password hashes for root and admin (SHA-512 crypt, "$6$").
    def crypt(pw, salt):
        return subprocess.run(["openssl", "passwd", "-6", "-salt", salt, pw],
                              check=True, capture_output=True, text=True).stdout.strip()
    open(os.path.join(root, "etc/shadow"), "w").write(
        f"root:{crypt('toor', 'ec200root')}:20375:0:99999:7:::\n"
        f"admin:{crypt('examplecam123', 'ec200adm')}:20375:0:99999:7:::\n"
        "nobody:*:20375:0:99999:7:::\n")
    os.chmod(os.path.join(root, "etc/shadow"), 0o600)

    # A TLS key and certificate baked into the image: a classic finding.
    run("openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "3650",
        "-subj", "/CN=ec200.examplecam.example/O=ExampleCam (example)",
        "-keyout", os.path.join(root, "etc/ssl/private/server.key"),
        "-out", os.path.join(root, "etc/ssl/certs/server.crt"), stderr=subprocess.DEVNULL)

    out = os.path.join(tmp, "rootfs.sqsh")
    run("mksquashfs", root, out, "-comp", "gzip", "-noappend", "-no-xattrs", "-all-root",
        "-mkfs-time", EPOCH, "-all-time", EPOCH, "-quiet")
    return open(out, "rb").read()


def build_splash():
    im = Image.new("RGB", (160, 64), (20, 32, 48))
    d = ImageDraw.Draw(im)
    d.rectangle([4, 4, 155, 59], outline=(90, 170, 220), width=2)
    d.ellipse([14, 18, 42, 46], outline=(90, 170, 220), width=3)
    d.text((54, 18), "ExampleCam", fill=(230, 240, 250))
    d.text((54, 34), "Model 200", fill=(150, 190, 220))
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def build_update(rng):
    # Plain header, then a payload that looks like AES output: no signature,
    # uniform bytes. The key isn't in the image, so it can't be opened.
    body = rng.randbytes(48 * 1024)
    return b"ECUP" + struct.pack("<HH", 1, 0) + rng.randbytes(16) + struct.pack("<I", len(body)) + body


def build_config(rng):
    serial = f"EC2-{rng.randint(0, 99999):05d}"
    pairs = [
        ("serial", serial), ("hw_rev", "C"), ("wifi_ssid", "BenchLab"),
        ("wifi_psk", "correct-horse-lab"), ("telnet_enabled", "1"),
        ("cloud_enabled", "1"), ("tz", "UTC"),
    ]
    blob = b"".join(f"{k}={v}".encode() + b"\x00" for k, v in pairs)
    return b"ECNV" + struct.pack("<I", len(blob)) + blob + b"\x00"


def header(parts):
    entries = b""
    for name, off, data in parts:
        entries += struct.pack("<8sIII", name.encode(), off, len(data), zlib.crc32(data))
    body = (b"ECFW" + struct.pack("<HH", 1, len(parts)) +
            MODEL.encode().ljust(16, b"\x00") + VERSION.encode().ljust(16, b"\x00") +
            BUILD_DATE.encode().ljust(16, b"\x00") + struct.pack("<I", FLASH_SIZE) + entries)
    return body + struct.pack("<I", zlib.crc32(body))


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Build the ExampleCam200 practice firmware image.")
    ap.add_argument("-o", "--output", default=os.path.join(here, "..", "examplecam200-v1.4.2.bin"))
    ap.add_argument("--seed", type=int, default=200, help="Seed for the filler bytes and serial. Default: 200.")
    args = ap.parse_args()
    for tool in ("dtc", "mkimage", "mksquashfs", "openssl"):
        if not shutil.which(tool):
            ap.error(f"{tool} not found; see the install line at the top of this file")

    rng = random.Random(args.seed)
    with tempfile.TemporaryDirectory() as tmp:
        data = {
            "dtb": build_dtb(tmp), "kernel": build_kernel(tmp, rng), "rootfs": build_rootfs(tmp),
            "splash": build_splash(), "update": build_update(rng), "config": build_config(rng),
        }
    image = bytearray(b"\xff" * FLASH_SIZE)
    parts = []
    for name, off, limit in LAYOUT:
        blob = data[name]
        if len(blob) > limit:
            raise SystemExit(f"{name} is {len(blob)} bytes, more than its {limit}-byte partition")
        image[off:off + len(blob)] = blob
        parts.append((name, off, blob))
    hdr = header(parts)
    image[:len(hdr)] = hdr
    open(args.output, "wb").write(image)
    print(f"Wrote {os.path.normpath(args.output)} ({len(image)} bytes)")
    for name, off, blob in parts:
        print(f"  {name:<7} 0x{off:05X}  {len(blob):6d} bytes  crc32 {zlib.crc32(blob):08x}")


if __name__ == "__main__":
    main()
