# Expected Results and Answers

Spoilers for [the exercise](../README.md). These are the results expected
for an **ATmega328P on an Arduino Uno with the Optiboot bootloader**, running
Blink. Another board, bootloader, or sketch will change some values; the
reasoning stays the same. Check them against your hardware before class.

## Answers

1. **`0x1E950F`**, the ATmega328P. (A plain ATmega328, without the P, is
   `0x1E9514`.) avrdude checks it against the part named with `-p m328p` and
   stops if they don't match.
2. Expect close to **32 KB**, most of it `0xFF`. avrdude drops trailing `0xFF`
   (erased flash), but an Uno's **Optiboot bootloader sits in the last 512
   bytes, from 0x7E00**, so the file runs all the way to the top. The gap
   between the end of the sketch and the bootloader is erased flash. A board
   without a bootloader gives a much smaller file.
3. `:10 0000 00 ... CC`: 0x10 (16) data bytes, at address 0x0000, record type
   00 (data), then the data, then a checksum: the two's complement of the sum
   of every other byte on the line, so the whole line sums to 0 (mod 256).
   The last line, `:00000001FF`, is record type 01: end of file.
4. The addresses, record types, and checksums. The binary is just the bytes,
   placed at their offsets, with any gaps filled.
5. **26 `jmp` instructions, 4 bytes each (0x00–0x67): the interrupt vector
   table.** The first entry is the **reset vector**, which runs at power-up
   and reset; the rest point to interrupt handlers, mostly a default
   "bad interrupt" handler for vectors the sketch doesn't use.
6. The C runtime's startup code: it clears `r1` (used as a constant 0), sets
   up the stack pointer, copies initialized data from flash to RAM
   (`__do_copy_data`), and zeroes uninitialized variables (`__do_clear_bss`),
   then calls `main`. Arduino's `main` calls `init()`, then `setup()` once and
   `loop()` forever.
7. For Blink, look for calls into `digitalWrite` and `delay` (the annotated
   listing marks the likely ones). Pin 13 on an Uno is port B, bit 5 (PB5);
   in the Arduino core it's reached through lookup tables, so the constant you
   see in the sketch's code is the pin number (13, `0x0D`), passed in a register.
8. String constants live in flash with the program (AVR is a Harvard
   architecture, and literals are copied to RAM at startup or read from flash
   with `PROGMEM`). Anything in flash is in the dump.
9. Arduino bootloaders usually set lock bits that protect the bootloader
   section but leave the application readable (often reported as `0x0F` or
   `0xCF`; the unused top bits read differently between avrdude versions). A
   manufacturer protecting their firmware would set the lock bits to disable
   reading. Then avrdude can't return the real contents; the only way to clear
   the lock is a chip erase, which wipes the flash.

## What was tested

These are expected results from the ATmega328P datasheet, avrdude's behavior,
and the Arduino AVR core. **The demo hasn't been run on hardware as part of
writing this answer key.** Check items 1, 2, and 9 on your own boards.
