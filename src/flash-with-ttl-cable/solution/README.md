# Answers

Spoilers for [the exercise](../README.md). Written for an ATmega328P Pro Mini
with the standard Arduino bootloader; check them against your boards.

1. TX is each device's output and RX its input. The adapter's output has to
   reach the board's input, and the board's output the adapter's input, so the
   lines cross.
2. DTR goes low when the IDE opens the port. Through the board's capacitor on
   the DTR/GRN pin, that pulses RESET, and the bootloader starts and listens
   for new firmware for a short time (well under a second for Optiboot) before
   running the sketch. Without DTR, you press the board's reset button just as
   the IDE finishes compiling and starts uploading; too early or too late, and
   the bootloader has already given up.
3. avrdude reports that the programmer isn't responding
   (`stk500_recv(): programmer is not responding`) or that it isn't in sync
   (`stk500_getsync()`). The adapter sent its commands, but nothing came back:
   the failure is at the wiring, before the bootloader was ever reached.
4. `Serial` is the ATmega328P's hardware UART on D0/D1. `Serial1` here is a
   `SoftwareSerial` on D2/D3: the CPU times every bit itself. It costs CPU
   time, works reliably only at lower baud rates, and turns off interrupts while
   sending, which can disturb other timing-sensitive code.
5. The sketch only sends on that port; the adapter only needs to receive
   (RX, from the board's software TX on D3) and to share a ground reference.
   The board is already powered by the first adapter.
6. Garbled characters, often with replacement characters (`�`). The receiver
   still sees start bits and samples the line, but at the wrong times, so it
   assembles the wrong bytes. That's what a wrong baud rate looks like on a
   real device's console, too: try the common rates until it's readable.
7. Opening the first adapter's port toggles DTR, which resets the board, so it
   starts over (and the first line may be cut off). The second adapter's DTR
   isn't connected to anything, so opening it doesn't reset anything. The same
   thing happens with an Uno over USB, which is why a device "reboots" when you
   open its serial monitor.

## What was tested

Not run on hardware as part of writing these answers; they describe the
expected behavior of the Arduino bootloader and SoftwareSerial.
