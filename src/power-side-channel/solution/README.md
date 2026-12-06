# Solution and Instructor Notes

Spoilers for [the exercise](../README.md).

| File | Purpose |
| --- | --- |
| `attack.py` | Recovers the PIN digit by digit (`python solution/attack.py` from the demo folder) |

## Answers

1. After the serial bump come repeated blocks of three small bumps (load the
   two digits, compare, branch), each about 110 µs long. Then come either two
   wide, low humps (the reject beep and LED blink) or six large, regular humps
   (the unlock motor).
2. No. Each capture starts up to ±25 µs off. A real scope triggers on
   something outside the chip (here, the keypad's serial line), and the chip
   takes a slightly different time to respond each time: interrupts, clock
   drift, and where the trigger lands in a sample period.
3. For a wrong first digit, about 0.65 ms from the first bump to the end of
   the beep. Each correct digit adds about 110 µs. An accepted PIN runs about
   1.3 ms, most of it the motor.
4. **4**. Its trace has one more compare block, so the reject beep starts
   about 110 µs later. `compare.py --text` shows its activity ending around
   870 µs instead of 760.
5. An early-exit, digit-by-digit compare:

   ```
   for i in 0..3:
       if guess[i] != pin[i]:
           reject()
           return
   unlock()
   ```

6. Each trace would sit at a different offset, so overlaying them shows a
   smear, and averaging blurs every feature (including the 110 µs step being
   measured) by the ±25 µs jitter. Averaging only helps traces that line up.
7. **4826**.
8. At most 40 guesses (10 per digit; 9 if you assume the last remaining
   option), against up to 10,000 by brute force. In practice the last digit
   is found by trying until one is accepted. `attack.py` uses 8 captures per
   guess, but with the default noise a single capture is enough.
9. Driving the lock motor: six large pulses, the biggest power draw in the
   trace.
10. Measured with `attack.py`'s method on the first digit, 10 trials each:

    | Noise | 1 capture | 4 | 16 | 64 |
    | --- | --- | --- | --- | --- |
    | 0.12 (default) | 10/10 | 10/10 | 10/10 | 10/10 |
    | 0.5 | 2/10 | 5/10 | 10/10 | 10/10 |
    | 1.0 | 0/10 | 0/10 | 3/10 | 10/10 |

    Random noise falls as 1 / √N: 4 captures halve it, 16 quarter it.
    At noise 1.0 the threshold-based alignment in `compare.py` also starts
    failing, which is why 16 captures aren't enough there. A better aligner
    (cross-correlate each trace against a reference) is a good extension.
11. A constant-time compare does the same work whatever the input:

    ```
    diff = 0
    for i in 0..3:
        diff |= guess[i] ^ pin[i]
    if diff == 0: unlock() else: reject()
    ```

    Real devices add a lockout or a growing delay after wrong guesses (it
    doesn't stop the leak, but caps how many guesses anyone gets), random
    delays (jitter that must be averaged out), and noise from other circuits
    running at the same time. Secure elements add hardware countermeasures.
12. The reject beep. It starts later for each correct digit, so a microphone
    or a high-speed phone camera on the LED could leak the same thing.
    110 µs is short, though; a real keypad would need a bigger difference, or
    many repeated measurements, for that to work.

## Teaching notes

- Treating `device.py` as a black box is on the honor system. The PIN is
  XOR-encoded so it doesn't show up by accident, not to stop anyone. If that
  matters, run `device.py` on a lab machine and expose `capture()` over a
  socket, or compile it.
- The Hamming-weight dependence of the compare bump (see "What to look for")
  is real in the simulation: each set bit in the guessed digit's ASCII code
  adds 0.03 to that bump. It's too small to use here without heavy
  averaging, and it's a lead-in to correlation power analysis on AES with a
  ChipWhisperer.
- Changing the PIN: encode the new one with
  `python -c "print([b ^ 0xA7 for b in b'1234'])"` and replace `_P` in
  `device.py`.

## What was tested

| Check | Result |
| --- | --- |
| `device.py` with a wrong PIN, a partly right PIN, and the right one; `--plot`, `--repeat` | Works; plots checked by eye |
| `compare.py` plot and `--text`, with and without `--noise`/`--repeat` | Works |
| `attack.py`, default and `--repeat 1`, run several times | Recovered 4826 every time |
| Noise/captures table in answer 10 | Measured as listed |
| Windows, macOS | Not run; pure Python + NumPy, no OS-specific code |
