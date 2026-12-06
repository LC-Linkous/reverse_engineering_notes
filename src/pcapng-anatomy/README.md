# pcapng Anatomy

A technician captured traffic while troubleshooting a (made-up) camera that
won't register with its cloud service, then attached the capture to the
ticket. The file says far more than the packets: who captured it, on what
machine, through which interfaces, with which filter, and it even carries
the keys to its own encrypted traffic. Work out everything this one file
reveals, solve the ticket, and learn how the pcapng format holds it all.

| | |
| --- | --- |
| **Topic** | Network Analysis → Packet Capture / Network Forensics ([README](../../README.md#packet-capture)) |
| **Gear** | None; the capture is included |
| **Software** | [Wireshark](https://www.wireshark.org/) (with `capinfos` and `editcap`), Python 3 (optional) |
| **Time** | About an hour |

> **Scope.** The camera, the company, the people, the addresses, and the keys
> are made up. The lesson is real: a capture file you share can identify
> your machine and your network, and can decrypt itself.

> **Spoilers.** [`solution/`](solution/) has the answers, a full pcapng
> decoder, and the scripts that build the file. Leave it closed until you've tried.

## What you will learn

- What pcapng adds over the older pcap format: multiple interfaces, comments,
  recording-machine details, name resolution, statistics, and embedded keys
- Where Wireshark shows that information (and where it doesn't, by default)
- How embedded TLS keys let Wireshark decrypt HTTPS, and what's left when they're removed
- What to strip from a capture before sharing it
- How the file is laid out: blocks, options, and per-interface timestamps

## What you need

### Hardware

- Any computer (Windows, macOS, or Linux). Nothing to plug in.

### Software

| What | Version | Get it |
| --- | --- | --- |
| Wireshark | 3.6 or newer (written against 4.2) | [wireshark.org/download](https://www.wireshark.org/download.html); see [LAB_SETUP](../../docs/LAB_SETUP.md#wireshark) |
| `capinfos`, `editcap` | Come with Wireshark | On Windows they're in `C:\Program Files\Wireshark\`; add that folder to your `PATH` or run them from there |
| Python (optional) | 3.8 or newer | For `pcapng_blocks.py`; no packages needed |

### Before you start

- Know how to open a capture and apply a display filter in Wireshark. The
  [Wireshark tool note](../../docs/tool_notes/wireshark.md) covers it.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/pcapng-anatomy
```

### 2. Read the file's metadata

Before looking at a single packet:

```
capinfos bench3-ticket4471.pcapng
```

In Wireshark, open the file and choose **Statistics → Capture File
Properties**. Both show the same information. Questions 1–4 go with this step.

### 3. Look at the packets

1. Add two columns: right-click any column header → **Column Preferences**,
   then add the fields `frame.interface_name` and
   `frame.packet_flags_direction`. (Or right-click those fields in a packet's
   details → **Apply as Column**.)
2. Turn on **View → Name Resolution → Resolve Network Addresses**.
3. Find the comments: they appear at the top of a packet's details, and
   `frame.comment` as a display filter shows only commented packets.

Questions 5–7 go with this step.

### 4. Solve the ticket

Filter on `http` and look at what the camera sends and receives. Then make
a copy with the keys removed and compare:

```
editcap --discard-all-secrets bench3-ticket4471.pcapng no-keys.pcapng
```

Questions 8–10 go with this step.

### 5. Take the format apart

Try converting it to the older pcap format:

```
editcap -F pcap bench3-ticket4471.pcapng old.pcap
editcap -F pcap -T ether bench3-ticket4471.pcapng forced.pcap
```

Then list its blocks:

```
python pcapng_blocks.py
python pcapng_blocks.py --hex | more
```

Questions 11–12 go with this step.

## What to look for

**The file (step 2)**

1. What machine recorded this, running what, with which program? Who
   captured it, and why?
2. How many interfaces are in the file? For each one: its name,
   description, address, link type, and timestamp precision. One interface has
   a MAC address in the metadata. Which company's network hardware is it, and
   what does that, plus the CPU, suggest about the laptop?
3. One interface has a capture filter. What is it, and what traffic did it
   keep out of the file? What does that suggest about how the technician was
   working?
4. The interface statistics at the end of the file count packets received
   and dropped. Did either interface lose packets? Why does that matter
   when you analyze a capture?

**The packets (step 3)**

5. Which packets came from which interface? Why do the VPN interface's
   packets have no Ethernet header?
6. On the VPN interface, each packet is marked inbound or outbound; on the
   other, none are. What does the direction tell you that addresses alone
   might not?
7. Wireshark shows hostnames for some addresses, including
   `bc200-bench3.lab.internal` and `sw-bench.lab.internal`. There are no DNS
   packets for those names in the file. Where do the names come from?

**The ticket (step 4)**

8. What does the camera send to the cloud when it registers, and what does
   the cloud answer? Why won't the camera register? (If you did
   [firmware-carving](../firmware-carving/), where have you seen this data before?)
9. Open `no-keys.pcapng`. What can you still learn about the HTTPS session
   without the keys?
10. List everything this file reveals beyond the packets themselves. Before
    attaching a capture to a public bug report, what would you remove, and how?

**The format (step 5)**

11. Why does `editcap -F pcap` refuse? When you force it with `-T ether`, the
    file is written. Open it: what happened to the VPN packets, and to the
    comments and other metadata?
12. Using `pcapng_blocks.py --hex`, decode the first block (the Section
    Header Block) by hand: the byte-order magic, the version, and each
    option's code, length, and value. Why are some options followed by zeros?

<details>
<summary>Hints</summary>

- 2: Wireshark resolves MAC address prefixes to manufacturers (its `manuf`
  file), or look the first three bytes up online.
- 3: Which program uses TCP port 3389?
- 5: A VPN tunnel carries IP packets, not Ethernet frames. Compare the link types.
- 7: Look at the block list from `pcapng_blocks.py`.
- 9: The ClientHello isn't encrypted. Look for the server name.
- 10: `editcap` has `--discard-capture-comment`, `--discard-all-secrets`,
  and `--discard-packet-comments`; anonymizing addresses needs another tool.
- 12: Every option is padded to a multiple of 4 bytes.

</details>

**Stretch goals**

- Extend `pcapng_blocks.py` to decode each block's options, and print the
  packet timestamps. The two interfaces use different timestamp units.
- Add your own comment to a packet in Wireshark (right-click → **Packet
  Comment**), save, and find it with `pcapng_blocks.py --hex`.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| `capinfos` or `editcap` not found | On Windows, run them from `C:\Program Files\Wireshark\` or add that folder to your `PATH` |
| The HTTPS isn't decrypted | Wireshark older than 3.0, or you opened `no-keys.pcapng` |
| No hostnames shown | **View → Name Resolution → Resolve Network Addresses** is off |
| The new columns are empty | Check the field names: `frame.interface_name`, `frame.packet_flags_direction` |

## Files

| File | Purpose |
| --- | --- |
| `bench3-ticket4471.pcapng` | The capture |
| `pcapng_blocks.py` | Lists the file's blocks (and hex-dumps them with `--hex`) |
| `solution/` | Spoilers: answers, a full decoder, and the scripts that build the file |
