# src/ — Runnable Demos

Hands-on, **tool-usage** demos that go with the notes in the main
[README](../README.md) and the companion [demo ideas](../docs/SUPPLEMENTARY_NOTES.md#demo-ideas).
Each demo is a self-contained folder with its own `README.md` and, where it has
Python dependencies, a `requirements.txt`.

> **Hard guardrail for every demo:** owned devices, sanctioned course hardware,
> or signals that are legal to receive. No transmitting on restricted bands, no
> touching networks or devices you don't own, and no cloning of real access
> credentials or IDs. This mirrors the warnings in the main README.

## Available

| Demo | Topic | Gear | What it shows |
| ---- | ----- | ---- | ------------- |
| [`pcapng-anatomy/`](pcapng-anatomy/) | Network → Packet Capture / Forensics | None (capture included) | Find everything a shared capture file reveals beyond its packets: machine details, interfaces, comments, hostnames, and embedded TLS keys. |
| [`examplecam-network-triage/`](examplecam-network-triage/) | Network → Protocol Analysis / Forensics | None (capture included) | Triage a camera's network traffic in Wireshark: passwords in plain text, a recovered snapshot, a telnet backdoor in use, and a heartbeat to an outside address. |
| [`uart-baud-hunt/`](uart-baud-hunt/) | Hardware → Signal Analysis | None (capture included) | Measure an unknown baud rate on a logic capture of a camera's serial console, decode its boot log, and see what the bootloader prompt gives away. |
| [`spi-flash-dump/`](spi-flash-dump/) | Hardware → Signal Analysis / Firmware | None (capture included) | Decode a bootloader reading SPI flash, using the chip's datasheet, and rebuild the firmware regions it read, verified by CRC32. |
| [`can-bus-reverse/`](can-bus-reverse/) | Hardware → Automotive / CAN | None (log included) | Match a driver's notes to a car's CAN log to find each signal's ID, bytes, and scaling, then see why an unauthenticated unlock command matters. |
| [`power-side-channel/`](power-side-channel/) | Hardware → Side-channel Analysis | None (simulated device) | Recover a keypad's PIN from simulated power traces: an early-exit compare leaks how many digits are right. |
| [`fsk-sensor-decode/`](fsk-sensor-decode/) | Wireless → Sub-GHz / ISM | None (recording included) | Demodulate a 2-FSK temperature sensor from an RTL-SDR recording, map its fields against notes, and identify its CRC. |
| [`ble-advertising-pcap/`](ble-advertising-pcap/) | Wireless → Bluetooth | None (capture included) | Inventory one minute of BLE advertising: address types, iBeacon and Eddystone by hand, leaky manufacturer data, and a phone that rotates its address but not its payload. |
| [`usb-hid-capture/`](usb-hid-capture/) | Hardware → Signal Analysis (USB) | None (capture included) | Read a USBPcap capture: enumerate devices from their descriptors, decode keyboard reports back into text (a password included), and expose a 'flash drive' that is really a keystroke injector. |
| [`dotnet-ilspy/`](dotnet-ilspy/) | Code → Software (.NET) | None (program included) | Decompile a C# app with ILSpy: metadata and build-path leaks, a hidden service password, a license keygen, and an encrypted API key in its resources. |
| [`pyinstaller-unpack/`](pyinstaller-unpack/) | Code → Software (Python) | None (program included) | Unpack a PyInstaller program: find the archive cookie, extract the PYZ, disassemble 3.13 bytecode, and recover a token, a leftover staging credential, and a hidden PIN. |
| [`obfuscated-script-triage/`](obfuscated-script-triage/) | Code → Software (triage) | None (sample included) | Safely triage an obfuscated (inert) script: find the exec sink, peel base64 and XORed char-code layers without running it, and extract IOCs including a split-up C2 URL. |
| [`file-format-reversing/`](file-format-reversing/) | Code → Software (binary formats) | None (files included) | Reverse an undocumented binary capture format by diffing sample files against a notebook: header fields, a channel table with float scales, int16 records, and a CRC-32 that catches a corrupted file. |
| [`avr-firmware-extract/`](avr-firmware-extract/) | Hardware → Firmware | Two AVR boards (ArduinoISP) | Extract flash off an AVR you own, then convert and disassemble it into readable assembly. |
| [`crackme-ghidra/`](crackme-ghidra/) | Code → Static Analysis | None (programs for Windows and Linux included) | Find three hidden passwords and keys in Ghidra, then patch a check so any password works. |
| [`firmware-carving/`](firmware-carving/) | Code → Firmware | None (image included) | Triage a made-up camera's flash image, extract its kernel and filesystem, and find the passwords, keys, and debug shell inside. |
| [`flash-with-ttl-cable/`](flash-with-ttl-cable/) | Hardware → Signal Analysis | A board without USB, two USB-TTL adapters | Upload firmware over a plain UART, then watch a hardware and a software serial stream side by side. |
| [`i2c-logic-capture/`](i2c-logic-capture/) | Hardware → Signal Analysis | None (capture included) | Decode a board's I2C boot traffic in PulseView and use the datasheets to read an EEPROM's contents, a sensor, and a page write. |
| [`ook-signal-decode/`](ook-signal-decode/) | Wireless → Sub-GHz / ISM | None (recording included) | Demodulate a 433.92 MHz doorbell remote's on-off keyed signal into bits, find its ID and button codes, and see why a fixed code can be replayed. |
| [`serial-monitoring/`](serial-monitoring/) | Hardware → Serial | A USB-serial device | Three small serial monitors: one port, two ports (hardware + software serial), and a port scanner. |
| [`unknown-protocol-pcap/`](unknown-protocol-pcap/) | Network → Protocol Analysis | None (capture included) | Work out an undocumented binary protocol from a packet capture, then write a decoder for it. |

## Running a demo

1. Read the demo's `README.md` first. Its **What you need** section lists the
   hardware and software, and **Steps** walks through the run from the
   beginning.
2. Install its Python dependencies, if it has any:

   ```
   cd <demo folder>
   pip install -r requirements.txt
   ```

3. Every script takes `--help`.

A virtual environment (`python -m venv .venv`) keeps each demo's packages
separate from the rest of your system.

## Adding a demo

Copy [`_template/`](_template/) to a new folder named for the demo (lowercase,
hyphens), fill in its README, and add a row to the table above. Each demo
README follows the same sections: summary table, scope, what you will learn,
**what you need** (hardware, software with versions and download links,
anything to do first), **steps** (numbered, from getting the files to a
working result, with the expected output), what to look for,
troubleshooting, files.

More demos are planned across the four core topics; the
[demo ideas](../docs/SUPPLEMENTARY_NOTES.md#demo-ideas) list is where they start.

## License

Code here is licensed under **GPL-2.0** (see the repo [LICENSE](../LICENSE));
the surrounding notes are CC-BY-SA-4.0.
