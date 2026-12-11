# Lab Setup

Everything the [demos](../src/) use, in one place, by operating system. Each
demo's README lists only what that demo needs; this page is for setting up a
machine (or a classroom of them) once.

For virtual machines, snapshots, and keeping lab work separate from your
everyday system, see [Lab & VM Setup](SUPPLEMENTARY_NOTES.md#lab--vm-setup)
in the supplementary notes.

## Which demos need what

| Tool | Demos | Required? |
| --- | --- | --- |
| [Python 3.8+](#python) | All except crackme-ghidra | Yes; pyinstaller-unpack also needs 3.13 |
| [Git](#git) | All (to get the files) | No; **Code → Download ZIP** works too |
| [Wireshark](#wireshark) | unknown-protocol-pcap, pcapng-anatomy, examplecam-network-triage, ble-advertising-pcap, usb-hid-capture | Yes for those demos |
| [Ghidra + JDK](#ghidra) | crackme-ghidra | Yes for that demo |
| [.NET runtime + ILSpy](#net-runtime-and-ilspy) | dotnet-ilspy | Yes for that demo |
| [binwalk](#binwalk) | firmware-carving | No; `carve.py` does the same steps |
| [PulseView](#pulseview) | i2c-logic-capture, uart-baud-hunt, spi-flash-dump | Yes for those demos |
| [Universal Radio Hacker](#universal-radio-hacker) | ook-signal-decode, fsk-sensor-decode | One of URH, rtl_433, or Python |
| [rtl_433](#rtl_433) | ook-signal-decode, fsk-sensor-decode | One of URH, rtl_433, or Python |
| [inspectrum](#inspectrum) | ook-signal-decode, fsk-sensor-decode | No |
| [Arduino IDE](#arduino-ide) | avr-firmware-extract, flash-with-ttl-cable | Yes for those demos |
| [OpenSSL](#openssl) | firmware-carving (stretch goal) | No |
| [A hex editor](#hex-editor) | crackme-ghidra (patching), any | No |

## Python

| OS | Install |
| --- | --- |
| Windows | [python.org/downloads](https://www.python.org/downloads/). Tick **Add python.exe to PATH** in the installer. Run as `python` (or `py`). |
| macOS | [python.org/downloads](https://www.python.org/downloads/) or `brew install python`. Run as `python3`. |
| Linux | Usually installed. Add `sudo apt install python3-venv python3-pip` on Debian/Ubuntu. Run as `python3`. |

Use a virtual environment per demo, or one for the whole repository, so
the demos' packages stay out of your system Python:

```
python -m venv .venv
.venv\Scripts\activate          # Windows (PowerShell or cmd)
source .venv/bin/activate       # macOS / Linux
pip install -r src/<demo>/requirements.txt
```

To install every demo's packages at once, from the repository root:

```
pip install -r src/avr-firmware-extract/requirements.txt -r src/can-bus-reverse/requirements.txt -r src/firmware-carving/requirements.txt -r src/fsk-sensor-decode/requirements.txt -r src/ook-signal-decode/requirements.txt -r src/power-side-channel/requirements.txt -r src/serial-monitoring/requirements.txt -r src/unknown-protocol-pcap/requirements.txt
```

The READMEs write `python`; on macOS and Linux, use `python3` if `python`
isn't found.

## Git

| OS | Install |
| --- | --- |
| Windows | [Git for Windows](https://git-scm.com/download/win). It also brings Git Bash, which has `file`, `strings`, `xxd`, and `openssl`. |
| macOS | `xcode-select --install`, or `brew install git` |
| Linux | `sudo apt install git` |

## Wireshark

| OS | Install |
| --- | --- |
| Windows | [wireshark.org/download](https://www.wireshark.org/download.html). The installer offers Npcap; it's only needed for live capture, not for opening files. |
| macOS | [wireshark.org/download](https://www.wireshark.org/download.html), or `brew install --cask wireshark` |
| Linux | `sudo apt install wireshark` (choose whether non-root users may capture). Opening files needs no special permissions. |

Run Wireshark as your normal user. Wireshark doesn't load Lua plugins
(such as the dissector in `unknown-protocol-pcap/solution/`) when it runs as root.

## Ghidra

Ghidra needs a 64-bit **JDK** (the full development kit, not only a runtime).

| Ghidra version | JDK |
| --- | --- |
| 12.1 | JDK 21 |
| Newer releases | Check the `GettingStarted` file inside the Ghidra download |

1. Install the JDK: [Adoptium Temurin](https://adoptium.net/temurin/releases/)
   (Windows `.msi`, macOS `.pkg`, Linux packages), or `brew install --cask temurin@21`.
2. Download Ghidra from
   [its releases page](https://github.com/NationalSecurityAgency/ghidra/releases)
   (the `.zip` under **Assets**) and unzip it anywhere.
3. Start it with `ghidraRun.bat` (Windows) or `./ghidraRun` (macOS, Linux).

Ghidra needs about 4 GB of RAM and 1 GB of disk. On macOS, the first start
may be blocked by Gatekeeper; allow it in **System Settings → Privacy & Security**.

## .NET runtime and ILSpy

The runtime runs .NET programs; ILSpy decompiles them.

| OS | .NET runtime (8 or newer) | Decompiler |
| --- | --- | --- |
| Windows | [dotnet.microsoft.com/download](https://dotnet.microsoft.com/download) | [ILSpy](https://github.com/icsharpcode/ILSpy/releases): the `selfcontained` zip needs nothing else |
| macOS | The installer from the same page, or `brew install dotnet` | [ILSpy for VS Code](https://marketplace.visualstudio.com/items?itemName=icsharpcode.ilspy-vscode), or `ilspycmd` |
| Linux | `sudo apt install dotnet-runtime-8.0` (Ubuntu 22.04+), or [Microsoft's instructions](https://learn.microsoft.com/dotnet/core/install/linux) | ILSpy for VS Code, or `ilspycmd` |

`ilspycmd` is a command-line ILSpy installed with
`dotnet tool install -g ilspycmd`; that needs the .NET **SDK**, not just
the runtime. Check what's installed with `dotnet --info`.

## binwalk

| OS | Install |
| --- | --- |
| Linux | `sudo apt install binwalk` (2.x), or binwalk 3 from [its repository](https://github.com/ReFirmLabs/binwalk) |
| macOS | `brew install binwalk` |
| Windows | Inside WSL: `wsl --install` in an administrator PowerShell, restart, then `sudo apt install binwalk` in the Ubuntu terminal. Your Windows drives are under `/mnt/c/`. |

binwalk 2.x refuses to extract when run as root unless given `--run-as=root`;
run it as your normal user.

## PulseView

Part of the sigrok project.

| OS | Install |
| --- | --- |
| Windows | Installer from [sigrok.org/wiki/Downloads](https://sigrok.org/wiki/Downloads) (nightly builds are recommended) |
| macOS | DMG from the same page. It's an Intel build; Apple Silicon Macs run it through Rosetta. |
| Linux | AppImage from the same page (`chmod +x`, then run it), or `sudo apt install pulseview` (often older) |

`sigrok-cli` (command-line decoding) has its own installer on the same
downloads page for Windows, and is `sudo apt install sigrok-cli` on Linux.

## Universal Radio Hacker

| OS | Install |
| --- | --- |
| Windows | `.exe` installer from [its releases page](https://github.com/jopohl/urh/releases) |
| macOS | `.dmg` from the releases page |
| Linux | `pip install urh`; see the [URH README](https://github.com/jopohl/urh) for distribution packages |

## rtl_433

| OS | Install |
| --- | --- |
| Windows | `.zip` from [its releases page](https://github.com/merbanan/rtl_433/releases) (`rtl_433-win-msvc-x64-*.zip`); unzip and run `rtl_433.exe` from a terminal |
| macOS | `brew install rtl_433`, or the Apple Silicon `.zip` from the releases page |
| Linux | `sudo apt install rtl-433`, or a build from the releases page |

## inspectrum

| OS | Install |
| --- | --- |
| Linux | `sudo apt install inspectrum` |
| macOS | `brew install inspectrum` |
| Windows | No official build; use Universal Radio Hacker instead |

## Arduino IDE

[arduino.cc/en/software](https://www.arduino.cc/en/software), for all three
operating systems. The AVR board package (for Uno and Pro Mini) is installed
by default; it includes `avrdude` and `avr-objdump`, which
`avr-firmware-extract` uses. Where to find them is in that demo's README.

USB-serial adapters may need a driver: FTDI, Silicon Labs CP210x, or WCH
CH340, depending on the chip (see `serial-monitoring` for how to tell).
On Linux, add yourself to the `dialout` group to use serial ports:
`sudo usermod -aG dialout $USER`, then log out and back in.

## OpenSSL

Included with macOS and most Linux systems. On Windows, use it from Git
Bash (it comes with Git for Windows).

## Hex editor

| OS | Suggestions |
| --- | --- |
| Windows | [HxD](https://mh-nexus.de/en/hxd/) |
| macOS | [Hex Fiend](https://hexfiend.com/) |
| Linux | `xxd` and `hexedit` on the command line; GHex or Okteta with a window |
| Any | [ImHex](https://imhex.werwolv.net/) (Windows, macOS, Linux) |
