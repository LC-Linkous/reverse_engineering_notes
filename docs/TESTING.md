# Testing

Where each demo has been checked, and what's left to check. Update this
file when you test a demo on a new system or change one.

**Key:** ✅ tested and working · ⚠️ partly tested (see notes) · ⬜ not tested yet · — not applicable

## Status

| Demo | Linux | Windows | macOS | Notes |
| --- | --- | --- | --- | --- |
| unknown-protocol-pcap | ⚠️ | ⬜ | ⬜ | Command-line only (Python, tshark); the Wireshark GUI steps haven't been run |
| crackme-ghidra | ⚠️ | ⬜ | — | Linux programs and both patches tested; Ghidra steps not run. Windows `.exe`s are built but haven't been run on Windows. macOS can't run the programs (by design) |
| firmware-carving | ⚠️ | ⬜ | ⬜ | binwalk 2.3 and `carve.py` tested; binwalk 3 not tested |
| i2c-logic-capture | ⚠️ | ⬜ | ⬜ | Decoded with sigrok-cli 0.7.2 and the Python decoder; the PulseView GUI steps haven't been run |
| ook-signal-decode | ⚠️ | ⬜ | ⬜ | rtl_433 23.11 and the Python scripts tested; URH and inspectrum not run |
| pcapng-anatomy | ⚠️ | ⬜ | ⬜ | capinfos, tshark, and editcap tested; the Wireshark GUI steps haven't been run |
| examplecam-network-triage | ⚠️ | ⬜ | ⬜ | Checked with tshark (fields, Export Objects, Decode As, Follow); the Wireshark GUI steps haven't been run |
| uart-baud-hunt | ⚠️ | ⬜ | ⬜ | Decoded with sigrok-cli 0.7.2 and the Python decoder; the PulseView GUI steps haven't been run |
| spi-flash-dump | ⚠️ | ⬜ | ⬜ | Decoded with sigrok-cli 0.7.2 (spi + spiflash) and rebuilt with the Python script; the PulseView GUI steps haven't been run |
| can-bus-reverse | ⚠️ | ⬜ | ⬜ | `can_log.py`, cantools with the DBC, and tshark tested; vcan replay and SavvyCAN not run |
| power-side-channel | ✅ | ⬜ | ⬜ | Pure Python + NumPy; all scripts and the attack tested |
| fsk-sensor-decode | ⚠️ | ⬜ | ⬜ | rtl_433 23.11 (`-A` and the flex decoder) and the Python scripts tested; URH and inspectrum not run |
| ble-advertising-pcap | ⚠️ | ⬜ | ⬜ | tshark dissection, filters, and the Python scripts tested; the Wireshark GUI steps haven't been run |
| usb-hid-capture | ⚠️ | ⬜ | ⬜ | tshark dissection, filters, and the Python scripts tested; the Wireshark GUI steps haven't been run |
| dotnet-ilspy | ⚠️ | ⬜ | ⬜ | Built with .NET SDK 8 (deterministic); the app, keygen, and resource decryption tested; no decompiler could be run (checked with monodis) |
| pyinstaller-unpack | ⚠️ | ⬜ | ⬜ | Program, `pyi_list.py`, `pyc_dis.py`, and the solution scripts tested; pyinstxtractor and decompilers not run |
| obfuscated-script-triage | ✅ | ⬜ | ⬜ | Pure Python; sample, peeler, and IOC extractor tested; sample confirmed inert |
| file-format-reversing | ✅ | ⬜ | ⬜ | Pure Python; samples, peeker, and parser tested; CRC catches the corrupted file |
| serial-monitoring | ⬜ | ⬜ | ⬜ | Needs hardware |
| flash-with-ttl-cable | ⬜ | ⬜ | ⬜ | Needs hardware |
| avr-firmware-extract | ⬜ | ⬜ | ⬜ | Needs hardware |

"Linux ⚠️" means the files and command-line tools were checked on Debian
(Python 3.13), but the steps a student follows in a graphical tool were
not. "Linux ✅" means the demo has no graphical steps and everything was run.

## How to test a demo

Follow its README exactly as a student would, on a machine that hasn't run
it before:

1. Start from a fresh download (**Code → Download ZIP** is a good test of the
   instructions, since a ZIP drops the execute bit on Linux programs).
2. Install only what the README's **What you need** section lists.
3. Do every numbered step, and check the expected output where the README
   gives one.
4. Answer the questions, then compare with `solution/`.
5. Note anything unclear, wrong, or different on your system in the checklist
   below, and update the table.

## Checklists

### unknown-protocol-pcap

- [ ] `pip install -r requirements.txt` and `python explore_capture.py` print hex dumps
- [ ] `capture.pcap` opens in Wireshark; Follow → TCP Stream → Hex Dump works per direction
- [ ] `python solution/decode.py` decodes all 47 messages
- [ ] The Lua dissector loads (`wireshark -X lua_script:solution/benchlink.lua capture.pcap`) and the display filters in `solution/README.md` work
- [ ] `python solution/make_capture.py --seed 7 -o variant.pcap` makes a capture that opens and decodes

### crackme-ghidra

- [ ] Checksums match `SHA256SUMS` (`Get-FileHash` on Windows, `sha256sum` on Linux)
- [ ] Each level runs and says `Access denied.` for a wrong input
- [ ] **Windows:** SmartScreen and antivirus behavior noted; programs run from PowerShell and cmd
- [ ] Ghidra (version: ____) imports and analyzes each level with default options
- [ ] Level 1: password visible in Defined Strings; `check_password` and `strcmp` visible
- [ ] Level 2: `secret` array and the XOR with `0x5A` visible in the decompiler
- [ ] Level 3: decompiler shows the `* 7 + 1337` and `% 10000` math (or how it does show it: ____)
- [ ] Patching: Patch Instruction + Export Program → **Original File** produces a working patched program; JZ→JNZ reverses the check; NOPs let everything through
- [ ] Hex-editor patch at the offsets in `solution/README.md` works on both builds

### firmware-carving

- [ ] `python carve.py scan`, `entropy`, `strings`, `hex`, `extract`, `dtb` all run
- [ ] `extract` unpacks the filesystem on this OS (PySquashfsImage)
- [ ] binwalk (version: ____) scan, `-E`, and `-e` behave as the README says; extraction folder name: ____
- [ ] `openssl passwd -6 -salt ec200adm examplecam123` matches the `admin` hash
- [ ] Answers in `solution/README.md` match what you see

### i2c-logic-capture

- [ ] PulseView (version: ____) opens `boot-i2c.sr`; channels D0 and D1 visible
- [ ] **File → Import** of `boot-i2c.vcd` works
- [ ] Menu and button names in steps 2–4 are right for this PulseView version
- [ ] I²C decoder with SCL = D1, SDA = D0 shows the transactions in `solution/README.md`
- [ ] Stacked decoders: 24xx EEPROM (with and without I²C filter) and LM75 behave as the answer key says
- [ ] `python solution/decode_i2c.py` runs

### ook-signal-decode

- [ ] `python iq_envelope.py` writes `envelope.png` showing two groups of bursts
- [ ] URH (version: ____) opens the `.cu8`; sample rate, Demodulated view, ASK, and Autodetect steps work as written; what bit length autodetect picks: ____
- [ ] rtl_433 (version: ____) `-A` and the built-in decoders give the results in the answer key
- [ ] The flex decoder line with `invert` prints `5a3c91` and `5a3c94`
- [ ] inspectrum (Linux/macOS) opens the file and shows the bursts
- [ ] `python solution/demod.py` prints 12 frames

### pcapng-anatomy

- [ ] `capinfos` shows the hardware, OS, application, comment, both interfaces, 4 resolved addresses, and 1 secret
- [ ] Wireshark (version: ____) **Statistics → Capture File Properties** shows the same
- [ ] The HTTPS decrypts with no setup; `--discard-all-secrets` removes it
- [ ] Columns `frame.interface_name` and `frame.packet_flags_direction` work; `frame.comment` filter finds 3 packets
- [ ] Hostnames from the Name Resolution Block appear with Resolve Network Addresses on
- [ ] `editcap -F pcap` refuses; `-T ether` writes a broken file as described
- [ ] `python pcapng_blocks.py` and `python solution/pcapng_dump.py` run

### examplecam-network-triage

- [ ] Capture File Properties, Protocol Hierarchy, Endpoints (with manufacturers), and Conversations match `solution/README.md`
- [ ] MQTT login, topics, and the broker's command are readable
- [ ] **Export Objects → HTTP** recovers the login page, form data, `snapshot.jpg`, and `u.sh`
- [ ] **Decode As** TELNET on 2323 and **Follow → TCP Stream** show the session
- [ ] **Telephony → RTP → RTP Streams** lists the video stream
- [ ] I/O Graph with `tcp.port == 4444` shows four spikes about 10 s apart

### uart-baud-hunt

- [ ] PulseView (version: ____) opens `boot-uart.sr`; cursors measure a bit near 8.7 µs
- [ ] UART decoder at 115200 on D0 decodes the log with no errors; D1 shows `x`, `printenv`, `boot`
- [ ] A wrong rate shows framing errors
- [ ] `sigrok-cli ... -B uart=rx` prints the whole log
- [ ] `python solution/decode_uart.py` estimates 115200 and decodes

### spi-flash-dump

- [ ] PulseView opens `boot-spi.sr` (4 channels, ~0.5 s)
- [ ] SPI decoder (mode 0) and stacked SPI flash decoder decode the six transactions
- [ ] `sigrok-cli -B spi=miso` and `-A spi=miso-data` work as the README says
- [ ] A student-style rebuild passes the header, dtb, and kernel CRC32s
- [ ] `python solution/rebuild_flash.py --compare ../firmware-carving/examplecam200-v1.4.2.bin` reports identical regions

### can-bus-reverse

- [ ] `python can_log.py summary` lists 12 IDs; `changes`, `compare`, `show`, and `plot` work
- [ ] Wireshark opens `drive.log` as CAN frames
- [ ] Linux: the vcan + `canplayer` + `cansniffer` steps work (or note where they don't)
- [ ] SavvyCAN (version: ____) loads `drive.log`
- [ ] `python -m cantools decode solution/benchbus.dbc < drive.log` decodes the signals

### power-side-channel

- [ ] `pip install -r requirements.txt` works
- [ ] `python device.py 0000 --plot trace.png` saves a trace and a plot
- [ ] `python compare.py 0000 1000 ... 9000` shows one guess (4) running longer; `--text` works without matplotlib
- [ ] `python solution/attack.py` prints 4826 and ACCEPTED
- [ ] `--noise 0.5 --repeat 16` still separates the right digit

### fsk-sensor-decode

- [ ] `python fsk_view.py` writes `fsk.png` with ten bursts; `--text` works
- [ ] URH (version: ____) opens the `.cu8` at 250 kHz, FSK autodetect gives clean NRZ bits
- [ ] inspectrum shows two parallel lines per burst
- [ ] `rtl_433 -r ... -A` detects FSK packages; the step 5 flex line prints 10 packets (Windows: double quotes)
- [ ] `python solution/demod.py` decodes 10 bursts with valid CRCs
- [ ] `python solution/crc_hunt.py` with the five packets finds poly 0x07

### ble-advertising-pcap

- [ ] Wireshark (version: ____) shows 753 LE LL packets; Capture File Properties shows the comment and hardware
- [ ] The README's display filters work
- [ ] Address and Signal dBm columns can be added
- [ ] `python ble_adv.py --summary`, `--addr ... --ad`, and `--rssi` work
- [ ] `python solution/decode_adv.py` prints all five devices

### usb-hid-capture

- [ ] Wireshark (version: ____) opens the capture; descriptors and strings show in the details
- [ ] The README's filters work; `usbhid.data` can be added as a column
- [ ] Device 4's reports show key names; device 3's show raw HID Data
- [ ] `python usb_hid.py --devices` and `--device 3 --changes` work
- [ ] `python solution/decode_keys.py --timing` prints both sessions

### dotnet-ilspy

- [ ] `dotnet app/BenchScope.dll --help` runs (.NET runtime: ____)
- [ ] ILSpy / VS Code extension / ilspycmd (which: ____) opens the DLL and shows the five classes
- [ ] The resource can be saved from the decompiler
- [ ] `python solution/keygen.py "Your Name"` key is accepted by `--activate`
- [ ] `python solution/decrypt_resource.py` on the saved resource prints the settings
- [ ] Stretch: dnSpyEx patch of `Licensing.Check` (Windows)

### pyinstaller-unpack

- [ ] `bin/benchsync --dry-run` runs (Linux only)
- [ ] `python pyi_list.py bin/benchsync` lists 13 entries
- [ ] pyinstxtractor (version: ____) with Python 3.13 extracts the PYZ
- [ ] `pyc_dis.py` works with 3.13 and gives the version message with another Python
- [ ] A decompiler (PyLingual / pycdc: ____) on `config.pyc`: note what it gets right
- [ ] `python solution/crack_pin.py` prints 472913

### obfuscated-script-triage

- [ ] `python solution/make_sample.py` regenerates `sample.py` to the same bytes
- [ ] `python peel.py sample.py` decodes the base64 layer
- [ ] `python peel.py sample.py --all` reaches the clean payload
- [ ] `python peel.py sample.py --all | python solution/iocs.py` lists the path and schtasks
- [ ] CyberChef route (optional) reaches the same cleartext

### file-format-reversing

- [ ] `python solution/make_samples.py` regenerates the five files + notes.txt (same bytes)
- [ ] `python peek.py samples/capture_01.bcap --length 80` dumps the header
- [ ] `python peek.py a b --diff` isolates the changed fields
- [ ] `python solution/parse_bcap.py` reads all five; values match notes.txt
- [ ] CRC check fails on capture_05, passes on the rest
- [ ] `--csv` and `--plot` (matplotlib) work

### serial-monitoring

- [ ] Board or adapter used: ____ (VID:PID ____)
- [ ] `loopCOM.py` finds the port; `readCOM.py` prints the device's output
- [ ] Linux: the `dialout` note is enough to get access
- [ ] Wrong baud, busy port, and auto-reset behave as the answer key says

### flash-with-ttl-cable

- [ ] Board and adapters used: ____
- [ ] Wiring tables are right; upload works with DTR connected
- [ ] Upload without DTR works with a manual reset
- [ ] `twoCOM.py` shows both streams; output timing is about 2¼ s per pair
- [ ] Answers in `solution/README.md` match

### avr-firmware-extract

- [ ] Arduino IDE version and tool paths on this OS: ____
- [ ] ArduinoISP upload and wiring (with the capacitor) work
- [ ] `extract_flash.py` reads `firmware.hex`; signature printed: ____
- [ ] `hex_to_bin.py`, `disassemble.py`, and `annotate.py --arduino` run
- [ ] File size and bootloader location match answer 2; lock bits read: ____

## Changes after testing

Record what you changed, so later testers know what's been fixed.

| Date | Demo | System | Change |
| --- | --- | --- | --- |
| | | | |
