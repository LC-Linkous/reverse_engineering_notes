# Instructor Notes

How the [demos](../src/) fit together, how long they take, where students
tend to get stuck, and how to make your own versions. Every demo's
`solution/` folder has its answers; this page is the overview.

## At a glance

| Demo | Topic | Time | Hardware | Builds on | Answer key |
| --- | --- | --- | --- | --- | --- |
| [unknown-protocol-pcap](../src/unknown-protocol-pcap/) | Network → Protocol Analysis | 1–2 h | None | — | [solution/SPEC.md](../src/unknown-protocol-pcap/solution/SPEC.md) |
| [crackme-ghidra](../src/crackme-ghidra/) | Code → Software | 1–2 h | None | Reading hex | [solution/README.md](../src/crackme-ghidra/solution/README.md) |
| [firmware-carving](../src/firmware-carving/) | Code → Firmware | 1–2 h | None | Reading hex | [solution/README.md](../src/firmware-carving/solution/README.md) |
| [i2c-logic-capture](../src/i2c-logic-capture/) | Hardware → Signal Analysis | ~1 h | None | — | [solution/README.md](../src/i2c-logic-capture/solution/README.md) |
| [ook-signal-decode](../src/ook-signal-decode/) | Wireless → Sub-GHz/ISM | 1–2 h | None | — | [solution/README.md](../src/ook-signal-decode/solution/README.md) |
| [pcapng-anatomy](../src/pcapng-anatomy/) | Network → Packet Capture | ~1 h | None | Wireshark basics; firmware-carving (optional) | [solution/README.md](../src/pcapng-anatomy/solution/README.md) |
| [examplecam-network-triage](../src/examplecam-network-triage/) | Network → Protocol Analysis | 1½–2 h | None | Wireshark basics; firmware-carving and pcapng-anatomy (optional) | [solution/README.md](../src/examplecam-network-triage/solution/README.md) |
| [uart-baud-hunt](../src/uart-baud-hunt/) | Hardware → Signal Analysis | ~1 h | None | i2c-logic-capture (PulseView basics) | [solution/README.md](../src/uart-baud-hunt/solution/README.md) |
| [spi-flash-dump](../src/spi-flash-dump/) | Hardware → Signal Analysis | 1–2 h | None | uart-baud-hunt; firmware-carving | [solution/README.md](../src/spi-flash-dump/solution/README.md) |
| [can-bus-reverse](../src/can-bus-reverse/) | Hardware → Signal Analysis | 1½–2 h | None | unknown-protocol-pcap (the same compare-many-messages method) | [solution/README.md](../src/can-bus-reverse/solution/README.md) |
| [power-side-channel](../src/power-side-channel/) | Hardware → Side-channel Analysis | 1 h | None | — | [solution/README.md](../src/power-side-channel/solution/README.md) |
| [fsk-sensor-decode](../src/fsk-sensor-decode/) | Wireless → Sub-GHz/ISM | 1½–2 h | None | ook-signal-decode | [solution/README.md](../src/fsk-sensor-decode/solution/README.md) |
| [ble-advertising-pcap](../src/ble-advertising-pcap/) | Wireless → Bluetooth | 1½ h | None | pcapng-anatomy (pcapng metadata), Wireshark basics | [solution/README.md](../src/ble-advertising-pcap/solution/README.md) |
| [usb-hid-capture](../src/usb-hid-capture/) | Hardware → Signal Analysis | 1½ h | None | Wireshark basics; pairs with ble-advertising-pcap | [solution/README.md](../src/usb-hid-capture/solution/README.md) |
| [dotnet-ilspy](../src/dotnet-ilspy/) | Code → Software | 1–1½ h | None | crackme-ghidra (same tasks on native code) | [solution/README.md](../src/dotnet-ilspy/solution/README.md) |
| [pyinstaller-unpack](../src/pyinstaller-unpack/) | Code → Software | 1 h | None | — | [solution/README.md](../src/pyinstaller-unpack/solution/README.md) |
| [obfuscated-script-triage](../src/obfuscated-script-triage/) | Code → Software | 1 h | None | — | [solution/README.md](../src/obfuscated-script-triage/solution/README.md) |
| [file-format-reversing](../src/file-format-reversing/) | Code → Software | 1½–2 h | None | unknown-protocol-pcap (same compare-and-deduce method) | [solution/README.md](../src/file-format-reversing/solution/README.md) |
| [serial-monitoring](../src/serial-monitoring/) | Hardware → Signal Analysis | ~30 min | USB-serial device | — | [solution/README.md](../src/serial-monitoring/solution/README.md) |
| [flash-with-ttl-cable](../src/flash-with-ttl-cable/) | Hardware → Signal Analysis | ~30 min | Pro Mini-type board, 2 USB-TTL adapters | serial-monitoring | [solution/README.md](../src/flash-with-ttl-cable/solution/README.md) |
| [avr-firmware-extract](../src/avr-firmware-extract/) | Code → Firmware | ~1 h | 2 Uno-class boards | serial-monitoring | [solution/README.md](../src/avr-firmware-extract/solution/README.md) |

Times are for a student working alone and include setup. Installing Ghidra
or PulseView for the first time can add 15–30 minutes; [LAB_SETUP.md](LAB_SETUP.md)
covers doing that ahead of time.

## Suggested orders

**No hardware, one per topic:** unknown-protocol-pcap → crackme-ghidra →
firmware-carving → i2c-logic-capture → ook-signal-decode. The first one
teaches the habits (compare many samples, find constants, counters, lengths,
and checksums) that the rest reuse.

**Hardware track:** serial-monitoring → flash-with-ttl-cable →
avr-firmware-extract → firmware-carving (the same questions, on a bigger image).

**The ExampleCam story:** firmware-carving → pcapng-anatomy →
examplecam-network-triage follow one made-up camera. The firmware has a
telnet backdoor and a shared API key; the technician's first capture shows
that key being rejected as revoked; the second shows the backdoor being used
from a device nobody can explain. Each stands alone, but together they make a
good capstone. i2c-logic-capture is from the same product family (both use
`EC2-` serial numbers) and fits alongside, with the same lesson: secrets
stored where anyone with a probe can read them.

## Where students get stuck

| Demo | Sticking point | Nudge |
| --- | --- | --- |
| unknown-protocol-pcap | Decoding per TCP segment, then losing sync at the segment with two messages | "Is TCP a message protocol?" Point them at `--stream` |
| unknown-protocol-pcap | Reading the freezer temperature as unsigned (~65,000) | "Could a temperature be negative?" |
| crackme-ghidra | Installing a runtime (JRE) instead of the full JDK | Check `javac -version`, not just `java -version` |
| crackme-ghidra | Windows SmartScreen or antivirus blocking the `.exe`s | Compare the checksum with `SHA256SUMS`; on lab machines, add an exception ahead of time |
| crackme-ghidra | Expecting JZ → JNZ to "unlock" the program | That's question 7's point; let them find it |
| firmware-carving | Treating every binwalk hit as real | Question 6: false matches inside compressed data |
| firmware-carving | binwalk on Windows | Use `carve.py`, or WSL |
| i2c-logic-capture | Decoder shows garbage | The channels are swapped; that's question 1 |
| i2c-logic-capture | Trusting the stacked LM75 decoder's 25.0 °C | The datasheet wins; the decoder assumes a 9-bit LM75 |
| ook-signal-decode | rtl_433's flex decoder "disagrees" with their bits | Bit polarity is a convention (`invert`) |
| ook-signal-decode | Taking rtl_433's product name as proof | A decoder identifies a format, not a product |
| pcapng-anatomy | Not seeing the metadata at all | It's in **Statistics → Capture File Properties**, not in the packet list |
| pcapng-anatomy | Expecting the hostnames to come from DNS packets | Question 7: the Name Resolution Block |
| examplecam-network-triage | Port 2323 traffic shows only as data | **Decode As** TELNET; Wireshark only decodes telnet on port 23 by default |
| examplecam-network-triage | Expecting Tools → Credentials to find the passwords | It doesn't cover form logins, MQTT, or RTSP; question 10 is about finding them by hand |
| uart-baud-hunt | Measuring one bit and getting 125000 or 111111 baud | At 1 MHz sampling, a bit is 8 or 9 samples: measure several bits and round to a standard rate |
| spi-flash-dump | The kernel's CRC fails | The fast read's dummy byte; or the -B output includes command-phase bytes and needs splitting per transaction |
| spi-flash-dump | Trusting the decoder's chip name (W25Q80DV) | Question 4: the JEDEC ID's capacity byte and the datasheet |
| can-bus-reverse | Can't find the RPM scale | Use the OBD-II replies on 7E8 as a reference: (256A + B) / 4 |
| can-bus-reverse | Treating 3B4 and 3E9 as the same thing | State (repeated) vs. command (sent once per press): question 4 |
| power-side-channel | Traces look identical | Compare guesses that differ in the first digit, and overlay them with `compare.py`; look at where the beep starts |
| power-side-channel | Averaging makes things worse | Traces weren't aligned first (question 6) |
| fsk-sensor-decode | Can't find where the data starts | Look for the end of the 1010... preamble: the next 16 bits (0x2DD4) are the same in every burst |
| fsk-sensor-decode | Transmission 3 doesn't match the notes | It isn't theirs: a neighbor's sensor (question 11) |
| ble-advertising-pcap | Eight addresses, can't tell how many devices | Compare the advertising data and when each address appears (question 14) |
| ble-advertising-pcap | Eddystone URL comes out wrong | The byte after the scheme is an expansion code (0x01 = ".org/"), not a character |
| usb-hid-capture | Decoded text has doubled or missing letters | Rollover: count only usage IDs not in the previous report (question 7) |
| usb-hid-capture | Can't see why device 4 is suspicious | Compare its product string with its interface class and protocol (question 4) |
| dotnet-ilspy | Can't find the service password with strings | It's a XORed byte array in `ServiceMenu`; decode it in Python |
| dotnet-ilspy | Resource decryption fails | Key is SHA-256 of `BenchScope-3.2.1`, first 16 bytes; IV is the file's first 16 bytes |
| pyinstaller-unpack | pyinstxtractor or `pyc_dis.py` errors about magic numbers | Bytecode is tied to its Python version: use Python 3.13 |
| pyinstaller-unpack | Can't find where the code is | `benchsync_cli` only imports; the package is inside `PYZ.pyz_extracted/benchsync/` |
| obfuscated-script-triage | Tempted to run it | Decode as data; never run an unknown script (step 2) |
| obfuscated-script-triage | A grep for the URL finds nothing | The C2 is split across string concatenation (question 11); reassemble it |
| file-format-reversing | Readings are huge or negative-looking | Samples are signed int16, and each channel has a float32 scale to apply |
| file-format-reversing | CRC never matches | Compute CRC-32 over the file minus the last 4 bytes |
| serial / TTL / AVR | Charge-only USB cables, missing drivers, the Linux `dialout` group | The troubleshooting tables in each README |

## Making your own versions

Every no-hardware demo's data is generated by a script in its `solution/`
folder, so you can make a version per group or per semester. The answer keys
describe the format and the method, so they still apply; only the values change.

| Demo | Command | What changes |
| --- | --- | --- |
| unknown-protocol-pcap | `python solution/make_capture.py --seed 7 --device LAB-B2` | Values, timing, ports, session id, device name |
| crackme-ghidra | Edit `solution/src/*.c`, then `solution/build.sh` (Linux, needs MinGW for Windows) | Passwords, key math; update the patch offsets and `SHA256SUMS` |
| firmware-carving | `python solution/build_image.py --seed 9` (Linux, needs squashfs-tools etc.) | Filler bytes, serial number; edit the script for passwords and keys |
| i2c-logic-capture | `python solution/make_capture.py --boot-count 41 --service-code 2604` | Boot count, checksum, service code |
| ook-signal-decode | `python solution/make_recording.py --remote-id 0x1F00D --seed 3` | Remote ID, noise |
| pcapng-anatomy | Edit `shb(...)` / `idb(...)` in `solution/make_pcapng.py` and rerun | Machine details, comments, names; `capture_tls.py` (Linux, root) records a new TLS session |
| examplecam-network-triage | Edit the functions and timings in `solution/make_capture.py` and rerun | Passwords, telnet commands, the outside address, beacon interval |
| uart-baud-hunt | `python solution/make_capture.py --baud 57600 -o variant` | Baud rate (edit `PRINTENV`/`BOOT` to match the log text) |
| spi-flash-dump | `python solution/make_capture.py` (regenerate after rebuilding the firmware-carving image) | Follows the firmware-carving image |
| can-bus-reverse | Change event times in `state()` in `solution/make_log.py` (and `drive_notes.txt`) | Event times; signal layout (keep `benchbus.dbc` in step) |
| power-side-channel | Change the PIN: replace `_P` in `device.py` (see solution/README.md) | The PIN; noise level; add a random delay to `capture()` to force better alignment |
| fsk-sensor-decode | Change `READINGS` in `solution/make_recording.py` (and `sensor_notes.txt`), or Manchester-encode the payload | Readings, IDs, CRC polynomial, line coding |
| ble-advertising-pcap | Edit the device functions and schedule in `solution/make_capture.py` | Payload formats, lock timing, rotation interval, RSSI paths |
| usb-hid-capture | Change the typed text or `PAYLOAD` in `solution/make_capture.py` | Password, commands, injected payload, injection speed |
| dotnet-ilspy | Edit `solution/src/Program.cs` (and `make_resource.py`), rebuild with `dotnet build -c Release` | Password, key algorithm constants, resource contents |
| pyinstaller-unpack | Edit `solution/src/` and rebuild with `build.sh` (Linux) | Token encoding, PIN, bundled settings |
| obfuscated-script-triage | Add a layer in `solution/make_sample.py` (reverse the base64, or hex-encode) | Encodings, XOR key, which IOCs are split |
| file-format-reversing | Edit the captures/settings in `solution/make_samples.py` | Channel counts, rates, devices, units, scales, which file is corrupted |

## About the answer keys

The `solution/` folders are public, on purpose: these are demos and
self-study material. For graded work, give students a version made with a
different seed or values (above), so the public answer key explains the
method but doesn't give away their numbers.

## Licensing

Code in `src/` is GPL-2.0 and the notes are CC-BY-SA-4.0 (see the main
README's [License](../README.md#license) section). The generated data files
(captures, recordings, images, and programs) are made by the scripts in this
repository and are covered by the same terms. Every device, company,
password, key, and address in them is made up.
