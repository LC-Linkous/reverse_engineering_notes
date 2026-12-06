# USB HID Capture

A Windows lab PC was running USBPcap while someone logged in to a server
over SSH. Partway through, a "flash drive" was plugged in. Work out what
devices were on the bus, read back everything that was typed (including
something that shouldn't be readable), and show that the flash drive wasn't
a flash drive.

| | |
| --- | --- |
| **Topic** | Hardware Analysis → Signal Analysis ([README](../../README.md#signal-analysis)) |
| **Gear** | None; the capture is included |
| **Software** | [Wireshark](https://www.wireshark.org/download.html), or Python 3 (no packages) |
| **Time** | About 1½ hours |

> **Scope.** The capture is generated for this exercise; the devices are
> made up, and the "attack" only writes one line to a text file. Capturing
> USB on a real machine records every keystroke, passwords included: only
> capture machines you own, and treat the capture like the passwords in it.

> **Spoilers.** [`solution/`](solution/) has the answers, a keystroke
> decoder, and the script that makes the capture. Leave it closed until
> you've tried.

## What you will learn

- What USB enumeration looks like: descriptors, and what each one claims
- How a keyboard reports keys (HID boot reports), and how to turn them back
  into text, including Shift, Backspace, and two keys held at once
- Why a USB capture is as sensitive as a keylogger
- How a "BadUSB" device works, and why a device's name proves nothing
- How timing tells a person from a script

## What you need

### Hardware

- Any computer (Windows, macOS, or Linux). Nothing to plug in.

### Software

| What | Version | Get it |
| --- | --- | --- |
| Wireshark | 3.6 or newer (tested with 4.x) | [wireshark.org/download](https://www.wireshark.org/download.html); see [LAB_SETUP](../../docs/LAB_SETUP.md#wireshark) |
| Python (optional) | 3.8 or newer | For `usb_hid.py`; no packages needed |

To capture USB yourself later: on Windows, the Wireshark installer offers
**USBPcap**; on Linux, load the `usbmon` module (`sudo modprobe usbmon`).
macOS needs extra steps. You don't need any of that for this demo.

### Before you start

- Keep the [HID Usage Tables](https://usb.org/document-library/hid-usage-tables-15)
  open at the **Keyboard/Keypad Page (0x07)**: it lists which number is
  which key. Many write-ups also reproduce the table.
- The [Wireshark tool note](../../docs/tool_notes/wireshark.md) covers
  filters and columns.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/usb-hid-capture
```

### 2. Open the capture

Open `bench-pc-usb.pcapng` in Wireshark. You should see about 1,900
packets over about 48 seconds, starting with **GET DESCRIPTOR** requests and
responses. **Statistics → Capture File Properties** shows what recorded it.

Addresses look like `1.3.1`: bus 1, device 3, endpoint 1. `host` is the PC.

### 3. Find the devices

Look at the **GET DESCRIPTOR Response** packets: DEVICE (vendor and product
IDs), CONFIGURATION (what kind of device, in the INTERFACE DESCRIPTOR), and
STRING (names). Filters:

| Filter | Shows |
| --- | --- |
| `usb.bDescriptorType == 1 && usb.irp_info.direction == 1` | Device descriptors (responses only) |
| `usb.bDescriptorType == 2 && usb.irp_info.direction == 1` | Configuration descriptors, with the interface class |
| `usb.bString` | String descriptors (names) |
| `usb.device_address == 4` | Everything to and from device 4 |

In Python:

```
python usb_hid.py --devices
```

Questions 1–5 go with this step.

### 4. Read the keyboards

Filter on one keyboard's reports, then right-click **HID Data** in the
packet details → **Apply as Column**:

```
usb.device_address == 3 && usbhid.data
```

Or in Python:

```
python usb_hid.py --device 3 --changes
```

Each report is 8 bytes. Work out what the bytes mean, then decode the
whole session into text using the HID Usage Tables. Do it by hand for the
first word, then write a script for the rest. Questions 6–10 go with this step.

### 5. Read the "flash drive"

Do the same for device 4. Questions 11–14 go with this step.

## Questions

**The devices**

1. How many devices are there? Which were already plugged in when the
   capture started, and which one arrived later? When?
2. For each device, what are its vendor ID, product ID, manufacturer,
   product name, and serial number?
3. What does each device's interface descriptor say it is (class, subclass,
   protocol)?
4. Device 4's descriptors disagree with each other. How? Which one decides
   what Windows does with the device?
5. After device 4 is set up, the host sends it a SET_REPORT with one byte.
   What is that byte? (Hint: it's for the keyboard's lights.)

**The person**

6. A keyboard report has 8 bytes. Which byte holds Shift, Ctrl, and the
   Windows key? Which bytes hold keys? What does an all-zero report mean?
7. Some reports have two keys in them. Why? How should a decoder decide
   which key was just pressed?
8. Decode device 3's session. What commands were typed?
9. What's the password? What did the person type first, and how did they
   fix it?
10. The SSH session is encrypted on the network. Why didn't that protect the
    password here?

**The "flash drive"**

11. Decode device 4's reports. What does it do first, and why does it wait
    afterward?
12. What command did it type? What would it do, and what would a real
    attacker have put there instead?
13. Measure the time between key presses for each keyboard. How would you
    tell a person from a script, without decoding a single key?
14. How could a PC defend against this? Which defenses would this device
    get past? (Look at its vendor and product IDs, and think about what an
    allowlist by VID/PID checks.)

<details>
<summary>Hints</summary>

- 1: `python usb_hid.py --devices` prints when each device was first seen.
- 4: Compare the product string with the interface class and protocol.
- 6: Find a report taken while a capital letter was typed.
- 7: Look for a report with two keys followed by one with only the second.
  A key press is a key that's in this report but wasn't in the previous one.
- 9: Usage 0x2A is Backspace.
- 11: Modifier bit 3 (0x08) is the left Windows key. Windows key + R opens
  the Run box.
- 13: `python usb_hid.py --device N` prints the time since the last report.

</details>

**Stretch goals**

- Write a decoder that prints the text each keyboard typed. Handle Shift,
  Backspace, and rollover.
- Export the keyboard reports with tshark and decode them in a spreadsheet
  or script:
  `tshark -r bench-pc-usb.pcapng -Y "usb.device_address == 3 && usbhid.data" -T fields -e frame.time_relative -e usbhid.data`
- Decode device 2's reports too. What's in its 4 bytes?
- Look up "Rubber Ducky", "BadUSB", and USB device control policies in
  Windows (Group Policy device installation restrictions).

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| No **HID Data** field, just "Leftover Capture Data" | Wireshark older than 3.x; update, or use `usb.capdata` in place of `usbhid.data` |
| A filter turns red | Field names vary a little between Wireshark versions; click the field and read its name in the status bar |
| Device 4's reports show key names but device 3's don't | Expected: Wireshark only decodes the bits when it saw the HID report descriptor, and that was only captured for device 4 |
| `usb_hid.py` shows no devices | It reads link type 249 (USBPcap) captures; Linux `usbmon` captures use a different header |
| Decoded text has stray letters | Each held key appears in every report until it's released; count only keys that weren't in the previous report |

## Files

| File | Purpose |
| --- | --- |
| `bench-pc-usb.pcapng` | The capture (USBPcap, Windows 11) |
| `usb_hid.py` | Lists the devices from their descriptors, and each device's reports with timing |
| `solution/` | Answers, a keystroke decoder, and the capture generator |
