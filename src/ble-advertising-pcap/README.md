# BLE Advertising Capture

Someone walked from the lab door to bench 3 holding a Bluetooth Low Energy
(BLE) sniffer. In that minute, every BLE device nearby announced itself
dozens of times, to anyone listening. Work out what each device is, what it
gives away without anyone connecting to it, and whether a phone that keeps
changing its address can still be followed.

| | |
| --- | --- |
| **Topic** | Wireless Analysis → Bluetooth ([README](../../README.md#bluetooth)) |
| **Gear** | None; the capture is included |
| **Software** | [Wireshark](https://www.wireshark.org/download.html), or Python 3 (no packages) |
| **Time** | About 1½ hours |

> **Scope.** The capture is generated for this exercise, and all the devices
> in it are made up. Advertising is broadcast to everyone, so receiving it is
> passive. Still, keep real captures to your own devices or a lab, and don't
> use what you learn to track people.

> **Spoilers.** [`solution/`](solution/) has the answers, a decoder for
> every device, and the script that makes the capture. Leave it closed until
> you've tried.

## What you will learn

- How BLE advertising works: three channels, advertising intervals, and the
  packet types (ADV_IND, ADV_NONCONN_IND, SCAN_REQ, SCAN_RSP)
- The four kinds of BLE address, and how to tell them apart from the first byte
- How advertising data is built from AD structures, and how to read the
  ones Wireshark leaves as raw bytes (iBeacon, Eddystone, manufacturer data)
- What signal strength (RSSI) over time tells you about where things are
- Why address randomization doesn't help if the payload never changes

## What you need

### Hardware

- Any computer (Windows, macOS, or Linux). No radio needed.

### Software

| What | Version | Get it |
| --- | --- | --- |
| Wireshark | 3.6 or newer (tested with 4.x) | [wireshark.org/download](https://www.wireshark.org/download.html); see [LAB_SETUP](../../docs/LAB_SETUP.md#wireshark) |
| Python (optional) | 3.8 or newer | For `ble_adv.py`; no packages needed |

### Before you start

- The [Wireshark tool note](../../docs/tool_notes/wireshark.md) covers
  display filters and adding columns.
- Useful references: the Bluetooth SIG's
  [Assigned Numbers](https://www.bluetooth.com/specifications/assigned-numbers/)
  (company IDs, AD types, appearance values) and the Core Specification,
  Vol 6 Part B (the link layer).

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/ble-advertising-pcap
```

### 2. Open the capture

Open `lab-walk.pcapng` in Wireshark. You should see 753 packets over about
60 seconds, with the protocol shown as **LE LL**. **Statistics → Capture File
Properties** shows the capture's comment and what recorded it.

Without Wireshark, list the same packets with Python:

```
python ble_adv.py | more
```

### 3. Find the devices

Add columns for the address and the signal strength: right-click
**Advertising Address** in the packet details → **Apply as Column**, then do
the same for **Signal dBm** under *Bluetooth Low Energy RF Info*. Sort by
address.

In Python:

```
python ble_adv.py --summary
```

Questions 1–4 go with this step.

### 4. Read the advertising data

Click into each device's packets and expand **Advertising Data**. Wireshark
names most AD structures, but leaves some as raw bytes ("Undecoded"). Decode
those by hand with the references above. Filters that help:

| Filter | Shows |
| --- | --- |
| `btle.advertising_address == e2:58:b1:04:3d:f7` | One device |
| `btcommon.eir_ad.entry.device_name` | Packets that include a name |
| `btcommon.eir_ad.entry.company_id == 0xffff` | Manufacturer data with company ID 0xFFFF |
| `btle.advertising_header.pdu_type == 3 \|\| btle.advertising_header.pdu_type == 4` | Scan requests and responses |

In Python, `python ble_adv.py --addr <first few bytes of an address> --ad`
splits one device's AD structures onto separate lines.

Questions 5–10 go with this step.

### 5. Follow the changes

Look at how each device's data and signal strength change over the minute.
In Wireshark, filter on one address and watch the **Signal dBm** column as
you scroll. For a table of every device's average signal strength, every
5 seconds:

```
python ble_adv.py --rssi
```

Questions 11–14 go with this step.

## Questions

**The devices**

1. How many different advertising addresses are there? How many devices do
   you think there are? (They're not the same number.)
2. Which packet types appear? Which devices are connectable and which aren't?
3. All the addresses are "random". The top two bits of the first byte say
   what kind. Sort each address into random static, resolvable private, or
   non-resolvable private.
4. How often does each device advertise? Why would a beacon pick a slower
   rate than a lock?

**What they say**

5. One device's manufacturer data starts with `4c 00 02 15`. What format is
   that? Decode its UUID, major, minor, and measured power. What do you think
   major and minor are used for here?
6. One device advertises service UUID 0xFEAA with service data. What format
   is that, and what does it broadcast? (The byte after the scheme is a
   code, not a character.)
7. Which devices give a name? What does the band's appearance value say it is?
8. Three devices use company ID 0xFFFF. What does that ID mean, and why
   would a shipping product never use it?
9. The lock's advertisement has only a 128-bit UUID. Search for it. What
   does it suggest about how the lock's app talks to it?
10. The lock's name and manufacturer data only appear in some packets. Which
    ones, and what has to happen first?

**What changes**

11. The band's manufacturer data changes every few packets. Work out its
    fields. What is it broadcasting, and who can read it?
12. The lock's scan responses change partway through. What changed, and when?
    Who could learn that, and from how far away?
13. Plot (or list) the signal strength of the door beacon, the room tag, the
    lock, and the band over time. Where was the sniffer at the start and the
    end? Why does the band barely change?
14. One phone changes its address every 15 seconds. How do you know these
    four addresses are the same phone? What should it have done
    differently? (Real phones change every 15 minutes or so; this one is sped
    up.)

<details>
<summary>Hints</summary>

- 1: Use `--summary`, or sort the address column. Then look at what each
  address sends, not just its address.
- 3: In Wireshark, the first byte of the address as shown is the
  most significant. `11xxxxxx` is static, `01xxxxxx` is resolvable private,
  `00xxxxxx` is non-resolvable.
- 5: Search for "iBeacon packet format". Major and minor are big-endian.
- 6: Search for "Eddystone-URL"; the URL scheme prefix and the expansion
  codes are listed in Google's Eddystone specification on GitHub.
- 11: Five bytes after the company ID: a version, then a little-endian
  number that only goes up, then two bytes that wander a little or stay put.
- 14: Compare the advertising data of the four addresses, and when each one
  starts and stops.

</details>

**Stretch goals**

- Turn `ble_adv.py` into a decoder that prints the band's readings and the
  lock's state over time.
- Look up how resolvable private addresses are made (an AES hash of a random
  part, with the device's Identity Resolving Key). Who can link them, and who
  can't?
- With a real nRF52840 dongle (or another sniffer) and the nRF Sniffer
  plug-in for Wireshark, capture the advertising from your own devices.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| Packets show as raw data, not LE LL | Very old Wireshark; update to 3.6 or newer |
| A filter turns red | Check the field name in the status bar after clicking a field; field names change between some Wireshark versions |
| No "Signal dBm" field | It's under *Bluetooth Low Energy RF Info*, above the link layer |
| `ble_adv.py` prints nothing | It reads link type 256 captures only; check the file name |
| An I/O graph of `btle_rf.signal_dbm` shows huge numbers | Some Wireshark versions treat the signed dBm value as unsigned in graphs; use the column or `ble_adv.py --rssi` |

## Files

| File | Purpose |
| --- | --- |
| `lab-walk.pcapng` | The capture: one minute of BLE advertising |
| `ble_adv.py` | Lists the packets, per packet or per address, with the AD structures split out |
| `solution/` | Answers, a full decoder, and the capture generator |
