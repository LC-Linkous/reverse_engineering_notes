# Solution and Instructor Notes

Spoilers for [the exercise](../README.md).

| File | Purpose |
| --- | --- |
| `decode_keys.py` | Decodes every keyboard's reports into text (`--timing` adds typing speed) |
| `make_capture.py` | Generates `../bench-pc-usb.pcapng` (pure Python; the timeline is in its docstring) |

`python solution/decode_keys.py --timing` from the demo folder prints:

```
== device 3: BenchKeys K100 (VID 0x1209 PID 0x0007) ==
keys pressed, as sent:
ssh admin@10.0.5.12
Tr0ub4dpr<BKSP><BKSP>or&3
uptime
exit

after backspaces:
ssh admin@10.0.5.12
Tr0ub4dor&3
uptime
exit

time between key presses: median 160 ms, min 68 ms, max 678 ms, spread (stdev) 155.7 ms; about 6 keys/s

== device 4: USB Flash Drive (VID 0x1209 PID 0x0008) ==
keys pressed, as sent:
<WIN+R>powershell -w hidden -c "'BenchUSB demo: this could have been anything' | Out-File $env:TEMP\benchusb.txt"
...
time between key presses: median 16 ms, min 16 ms, max 458 ms, spread (stdev) 42.5 ms; about 62 keys/s
```

## Answers

1. Three devices. Devices **2** and **3** were already connected: USBPcap
   recorded their descriptors at the start (it does this for connected
   devices, so the capture shows what's there). Device **4** enumerates at
   **38.2 s**.
2. | Device | VID | PID | Manufacturer | Product | Serial |
   | --- | --- | --- | --- | --- | --- |
   | 2 | 0x1209 | 0x0006 | BenchLab | BenchPoint M20 | M20-004417 |
   | 3 | 0x1209 | 0x0007 | BenchLab | BenchKeys K100 | K100-019283 |
   | 4 | 0x1209 | 0x0008 | Generic | USB Flash Drive | 0000000000001 |

   VID 0x1209 belongs to pid.codes, which hands out product IDs to
   open-source hardware; PIDs 0x0001–0x0010 are its test range, which
   is why this exercise uses them.
3. All three are **HID (class 0x03), boot interface (subclass 1)**:
   device 2 protocol 2 (**mouse**), devices 3 and 4 protocol 1 (**keyboard**).
4. Device 4's strings say "Generic" "USB Flash Drive", but its interface
   says boot keyboard, and it has no mass-storage interface (class 0x08).
   Windows loads drivers by class, not by name, so it becomes a keyboard.
   The strings are just text the device chooses, and so is everything else
   in the descriptors, the VID and PID included.
5. **0x01**: the LED output report with **Num Lock** on. Windows syncs the
   lock lights to every new keyboard.
6. Byte 0 is the **modifiers** (bit 0 Left Ctrl, 1 Left Shift, 2 Left Alt,
   3 Left GUI, 4–7 the right-hand ones). Byte 1 is reserved (always 0).
   Bytes 2–7 hold up to **six keys** currently down, by usage ID. All zeros
   means every key is up.
7. **Rollover**: fast typists press the next key before letting go of the
   last, so both are down at once. The report lists every held key, not
   just the newest, so a decoder must compare with the previous report and
   count only usage IDs that weren't there before. Reading byte 2 alone
   drops or doubles letters.
8. `ssh admin@10.0.5.12`, then the password, then `uptime`, and at the end
   `exit`.
9. **`Tr0ub4dor&3`**. They typed `Tr0ub4dpr`, pressed Backspace twice
   (usage 0x2A), and typed `or&3`. The `T` and `&` show Shift (0x02) in
   byte 0.
10. SSH encrypts what leaves the PC; the keyboard sends every keystroke to
    the PC in the clear, before any software sees it. Anything that can
    record USB traffic (USBPcap with admin rights, a hardware keylogger
    between keyboard and PC, or a compromised hub) sees the password.
11. **Win+R** (byte 0 = 0x08, key 0x15 = R) to open the Run box, then a
    pause of about 450 ms for the box to appear. Injectors wait because
    they can't see the screen: keys typed before the window opens are lost.
12. `powershell -w hidden -c "'BenchUSB demo: this could have been anything' | Out-File $env:TEMP\benchusb.txt"`
    and Enter. It starts PowerShell with a hidden window and writes one
    line to `%TEMP%\benchusb.txt`. A real payload would download and run
    something, add a user, or steal saved credentials, with the same
    hidden window and the same speed.
13. Device 3: about 160 ms median between presses, from 68 ms up, with
    lots of variation and occasional rollover. Device 4: **exactly 16 ms**
    between presses (8 ms down, 8 ms up, one per polling interval), about
    62 keys per second, with no variation at all and no rollover. A device
    that starts typing 1.6 s after it's plugged in, at a perfectly steady
    60+ keys per second, isn't a person. (Some tools add random delays to
    hide this; it's still a strong signal.)
14. Options: device control policies (Windows Group Policy "device
    installation restrictions"), blocking new keyboards until a user
    approves them (some endpoint tools do this), keystroke-timing detection,
    locking the screen when away, disabling the Run box, PowerShell
    Constrained Language Mode or application allowlisting, and simply not
    leaving machines unlocked with unknown USB devices around. **An
    allowlist by VID/PID won't stop it**: the device sends whatever IDs it
    likes, so it can copy those of an allowed keyboard.

## Teaching notes

- Question 10 is the one students remember. If you capture a live demo
  in class, use a throwaway password.
- Decoding by hand for one word, then scripting, is the intended path.
  `usb_hid.py` deliberately stops at the raw reports.
- Rollover shows up early in the first command (the space and the `a` of
  `admin` overlap at 5.88 s), so naive decoders fail quickly.
- Linux captures (`usbmon`) use a different header (link type 220), so
  `usb_hid.py` won't read them; Wireshark handles both.
- A natural lab follow-up, with hardware: a Raspberry Pi Pico running a
  keystroke-injection script on a lab machine, captured with USBPcap or
  usbmon, compared with this capture.

## What was tested

| Check | Result |
| --- | --- |
| `make_capture.py` regenerates the file (fixed seed) | Works |
| tshark 4.x: descriptors, string descriptors, SET_IDLE, HID report descriptor, SET_REPORT, interrupt reports (`usbhid.data`); device 4's reports decoded to key names | All dissect cleanly; no malformed packets |
| The README's display filters and the tshark export command | Checked |
| `usb_hid.py` (`--devices`, `--device N`, `--changes`) and `decode_keys.py --timing` | Work; output above |
| Wireshark GUI steps | Not run |
| Windows, macOS | Not run; the Python scripts have no OS-specific code |
