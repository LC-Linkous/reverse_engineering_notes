# Answers

Spoilers for [the exercise](../README.md). Values depend on your hardware;
check them on yours.

1. The hardware ID names the USB chip that turns USB into serial, not the
   device behind it. Common IDs:

   | VID:PID | Chip |
   | --- | --- |
   | `1A86:7523` | WCH CH340 (many clone boards and cheap adapters) |
   | `0403:6001` | FTDI FT232R |
   | `10C4:EA60` | Silicon Labs CP210x |
   | `2341:0043` | Arduino Uno R3 (its ATmega16U2 acting as the USB-serial chip) |

   This is component ID without opening the case: the IDs are public, and they
   tell you which driver and which datasheet you need.
2. Usually the sketch's first output, from the start. Opening the port
   lowers DTR, and the Uno's auto-reset circuit turns that into a reset
   pulse: the bootloader runs, then the sketch starts over. Anything printed
   in the first few hundred milliseconds may be lost while the port settles.
3. Garbled characters, often `�` (the replacement character). The receiver
   still finds start bits, but samples the wrong moments, so it builds the
   wrong bytes. To find an unknown rate, try the common ones (9600, 19200,
   38400, 57600, 115200) until the text is readable; or measure the shortest
   pulse on the TX line with a logic analyzer or scope: 1 / (bit time) is the baud rate.
4. The second program can't open the port: on Windows, `Access is denied`; on
   Linux and macOS, usually `Resource busy` or a similar error. A serial port is
   opened exclusively by one program at a time.
5. `scan_ports()` opens each port, waits 1 second, and checks for data. A
   device that prints less often than that (every 2 seconds, say) can be
   silent during the window. Opening the port can also reset an Arduino,
   and the sketch may not print again before the second is up.
6. `readline()` returns at a newline, or when the 1-second timeout runs out.
   A prompt with no newline appears about a second late, when the timeout
   hands back the partial line.
7. `errors="replace"`. It shows where bad bytes were (`�`), which is evidence:
   a wrong baud rate, binary data mixed into text, or a boot ROM talking at a
   different speed. `errors="ignore"` throws them away silently, which can make
   a garbled stream look like clean but incomplete text.

## What was tested

These follow from the code in this folder and pyserial's behavior; they
weren't run on hardware while writing this answer key.
