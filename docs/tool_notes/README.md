# Tool Notes

Short, practical notes on individual tools from [The Table](../../README.md#the-table):
how to install them, the first few commands worth knowing, and the problems
people usually hit. The main README says *what* a tool is for; a tool note
says *how to start using it*.

## Notes

| Tool | Topic | Used in |
| --- | --- | --- |
| [avrdude](avrdude.md) | Firmware: reading and writing AVR chips | avr-firmware-extract |
| [binwalk](binwalk.md) | Firmware: signature scanning, entropy, extraction | firmware-carving |
| [Ghidra](ghidra.md) | Code: disassembly, decompiling, patching | crackme-ghidra |
| [ILSpy](ilspy.md) | Code: decompiling .NET programs | dotnet-ilspy |
| [PulseView and sigrok-cli](pulseview-sigrok.md) | Hardware: logic captures and protocol decoding | i2c-logic-capture, uart-baud-hunt, spi-flash-dump |
| [pyserial](pyserial.md) | Hardware: serial ports from Python | serial-monitoring, flash-with-ttl-cable, avr-firmware-extract |
| [rtl_433](rtl_433.md) | Wireless: ISM-band decoding and pulse analysis | ook-signal-decode, fsk-sensor-decode |
| [Universal Radio Hacker](urh.md) | Wireless: demodulating and labeling signals | ook-signal-decode, fsk-sensor-decode |
| [Wireshark](wireshark.md) | Network: captures, filters, dissectors | unknown-protocol-pcap, pcapng-anatomy, examplecam-network-triage, ble-advertising-pcap, usb-hid-capture |

Installing each one is covered in [LAB_SETUP.md](../LAB_SETUP.md).

## Writing a note

Copy [`_TEMPLATE.md`](_TEMPLATE.md) to `<tool-name>.md` (lowercase, hyphens),
fill it in, and add a row to the table above. Keep it to what a beginner needs
on day one, and link to the tool's own documentation for everything else.

Suggestions for new notes are welcome through the
[new tool or resource](../../.github/ISSUE_TEMPLATE/2-new-tool-or-resource.yml)
issue form.
