# Solution and Instructor Notes

Spoilers for [the exercise](../README.md).

| File | Purpose |
| --- | --- |
| `build_image.py` | Builds `../examplecam200-v1.4.2.bin` from scratch (Linux) |

## Layout

| Offset | Part | Size | Format | Found by a scan? |
| --- | --- | --- | --- | --- |
| `0x00000` | header | 184 bytes | Custom `ECFW` header (below) | No |
| `0x01000` | dtb | 977 bytes | Flattened device tree | Yes |
| `0x02000` | kernel | 45,378 bytes | U-Boot uImage, gzip payload | Yes |
| `0x20000` | rootfs | 4,096 bytes | SquashFS 4.0, gzip | Yes |
| `0x60000` | splash | 1,879 bytes | PNG, 160 × 64 | Yes |
| `0x62000` | update | 49,180 bytes | `ECUP` header + random-looking payload | No |
| `0x70000` | config | 121 bytes | `ECNV` key=value store | No |

Everything else is `0xFF`. The sizes are for the default build (`--seed 200`).

## The header

Little-endian: 60 bytes of fields, a 6-entry table (120 bytes), then a CRC32
of everything before it, for 184 bytes in all.

| Offset | Size | Field |
| --- | --- | --- |
| 0 | 4 | Magic `ECFW` |
| 4 | 2 | Header version (1) |
| 6 | 2 | Partition count (6) |
| 8 | 16 | Model, `ExampleCam200` |
| 24 | 16 | Firmware version, `1.4.2` |
| 40 | 16 | Build date, `2025-10-14` |
| 56 | 4 | Flash size, `0x80000` |
| 60 | 20 × 6 | Table: name (8, padded with zeros), offset (4), size (4), CRC32 (4) |
| 180 | 4 | CRC32 of bytes 0–179 |

## Answers

1. `data`. There's no standard magic number at offset 0; the header is custom.
2. The model and build date from the header (the version, `1.4.2`, is only
   five characters, so it appears only with `--min 5` or lower); the partition names;
   the device tree's text (model, boot arguments, partition labels); and near
   the end, `wifi_ssid=BenchLab` and `wifi_psk=correct-horse-lab`. There's no
   `Linux version` string and none of the filesystem's contents, because both
   are compressed.
3. As in the header table above. `00 10 00 00` for offset 0x1000 shows it's
   little-endian.
4. Low or mixed at the header and device tree, close to 1.0 from about
   0x3000 to 0xD000 (compressed kernel), mixed at 0x20000 (small compressed
   filesystem), mixed at the PNG, close to 1.0 from 0x62000 to 0x6E000
   (update), near 0 at the config block, and exactly 0 (all `0xFF`) everywhere else.
5. dtb, kernel, rootfs, and splash are recognized. `update` and `config`
   aren't: they use custom formats with no known signature.
6. binwalk 2.x reports Zlib at `0x3567` (inside the kernel's gzip stream),
   `0x60029` (the PNG's own compressed image data: a real zlib stream, but
   part of the PNG), and `0x62B2A` (inside the update payload). The exact
   offsets of the false ones change when the image is rebuilt. A zlib header is only 2 bytes, so random-looking data
   contains one every few kilobytes by chance. `carve.py` only reports a
   match if the data after it really decompresses, and it skips anything
   inside a region it has already identified.
7. `console=ttyS0,115200`: 115200 baud. `memory@80000000` with
   `reg = <0x80000000 0x4000000>`: 64 MiB. `root=/dev/mtdblock3`: partitions
   count from 0 in the order the `partitions` node lists them (header, dtb,
   kernel, rootfs, ...), so partition 3 is `rootfs` at 0x20000.
8. Linux 4.19.232-examplecam, built with GCC 9.3.0 from Buildroot 2021.02.
9. - `root`, `admin`, and `nobody`. The hashes start with `$6$`: SHA-512 crypt.
   - `etc/examplecam/device.conf`: `admin_pass=examplecam123` and
     `cloud_api_key=ECK-EXAMPLE-4f2a9c7e1d8b6035`.
   - `etc/ssl/private/server.key`: an RSA private key, the same in every
     device that ships this firmware, so anyone with the image can impersonate
     any of them.
   - `etc/init.d/rcS` starts `telnetd -p 2323 -l /bin/sh`, a root shell with no
     login on port 2323, under a comment saying to remove it before release.
10. Encrypted. Compressed formats have a header describing the data, and they
    decompress; `update` has only a short `ECUP` header (version, a 16-byte
    value that looks like an IV, and a length), then uniform bytes that no
    decompressor accepts. Entropy alone can't tell the two apart. `config`
    holds the serial number, hardware revision, Wi-Fi SSID and password in plain text,
    `telnet_enabled=1`, and other settings.

**Stretch:** `openssl passwd -6 -salt ec200adm examplecam123` reproduces the
`admin` hash in `etc/shadow`, so the account password and the plain-text
config password are the same. The `root` password is `toor`
(`openssl passwd -6 -salt ec200root toor`).

## Rebuilding and variants

```
sudo apt install squashfs-tools u-boot-tools device-tree-compiler openssl python3-pil
python build_image.py                    # the default image
python build_image.py --seed 9 -o variant.bin
```

The seed changes the filler bytes and the serial number. The layout and
the findings stay the same, so these answers still apply. To change the
findings themselves (passwords, the API key, the telnet port), edit
`ROOTFS_FILES`, `build_config()`, and the `crypt(...)` calls in
`build_image.py`. The TLS key is generated fresh on every build.

## What was tested

The image was checked with `file`, binwalk 2.3 (`binwalk`, `binwalk -E`,
`binwalk -e`), and every `carve.py` command. `carve.py dtb` output was
compared against `dtc` for the model, boot arguments, and partition labels.
`carve.py` hasn't been run on Windows or macOS yet; it uses only the Python
standard library plus PySquashfsImage, which is pure Python.
