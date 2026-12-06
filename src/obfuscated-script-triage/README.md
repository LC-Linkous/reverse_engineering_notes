# Obfuscated Script Triage

`sample.py` is a deliberately obfuscated script. Your job is to work out
what it would do **without ever running it**: peel the encoding layers,
read the hidden code, and write down the indicators of compromise (IOCs)
you'd hand to a colleague. This is the everyday skill behind triaging a
suspicious script, done safely.

| | |
| --- | --- |
| **Topic** | Code Analysis → Software ([README](../../README.md#software)) |
| **Gear** | None; the sample is included |
| **Software** | Python 3, a text editor; [CyberChef](https://gchq.github.io/CyberChef/) (a website) is handy |
| **Time** | About 1 hour |

> **This sample is inert and safe.** Its hidden payload only prints a line
> and writes one harmless marker file to your temp folder. It never uses the
> network (the address inside is a non-existent `.invalid` domain) and
> installs nothing. The realistic-looking strings inside are there to give
> you something to find.
>
> **Still, treat it like the real thing and never run it.** The entire point
> of triage is to analyze statically. On an actual sample, running it is how
> you get compromised. Build the habit here, where it's free. And keep real
> samples to files you're authorized to analyze.

> **Spoilers.** [`solution/`](solution/) has the answers, the clean payload,
> an IOC extractor, and the generator that built the sample. Leave it closed
> until you've tried.

## What you will learn

- A safe triage workflow: static first, and what "static" rules out
- How layered obfuscation works (encoding, character codes, XOR, string
  splitting) and how to peel it one layer at a time
- How to recognize the "sink" (`exec`, `eval`, `compile`) and the "source"
  it runs
- How to decode without executing, by hand and with a small tool
- What an IOC is, and how to extract one even when it's been split up to
  dodge a simple search

## What you need

### Hardware

- Any computer (Windows, macOS, or Linux).

### Software

| What | Version | Get it |
| --- | --- | --- |
| Python | 3.8 or newer | [python.org/downloads](https://www.python.org/downloads/). Used only to *decode*, never to run the sample |
| A text editor | Any | To read the sample and the decoded layers |
| CyberChef (optional) | — | [gchq.github.io/CyberChef](https://gchq.github.io/CyberChef/): a browser tool for base64, XOR, etc. Nothing to install |

### Before you start

- Nothing. If you want to run the sample to confirm it's harmless, do it in
  a throwaway virtual machine, not on your own account; that's the rule for
  any sample, even one you were told is safe.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/obfuscated-script-triage
```

### 2. Read it, don't run it

Open `sample.py` in a text editor. Read the first few lines. Questions 1–3
go with this step. **Do not run it.**

### 3. Find the sink

A loader always has to hand the hidden code to something that runs it. Find
that call. What does it wrap? Question 4 goes with this step.

### 4. Peel the first layer

Decode what the sink wraps, *as data*, without running it. You can do this
in CyberChef (paste the base64, "From Base64"), in a Python prompt with
`base64.b64decode(...)` and `print` (never `exec`), or with the included
tool:

```
python peel.py sample.py
```

Questions 5–6 go with this step.

### 5. Peel the rest

The first layer reveals another one. Keep going until you reach plain code.
`peel.py --all` decodes as far as it recognizes:

```
python peel.py sample.py --all
```

Questions 7–9 go with this step.

### 6. Write down the IOCs

From the cleartext, list what you'd share: addresses, file paths,
persistence commands. Then answer: would a simple search of the *original*
`sample.py` have found them? Question 10–12 go with this step.

## Questions

**First look**

1. What does the top of the file claim to be? Why would a script lie about
   that?
2. How long is the file, and how much of it is readable? What does that tell
   you before you decode anything?
3. Why is reading an obfuscated script safe, but running it to "just see
   what it does" dangerous?

**The sink**

4. Which function actually runs the hidden code? List the ones to watch for
   in Python (and their equivalents in PowerShell and JavaScript).

**Peeling**

5. How is the first layer encoded? Decode it and read it.
6. The decoded layer is itself a loader. How does it hide its code this
   time? (Look at what it builds before it runs it.)
7. There's a one-byte operation applied to every value. What is it, and what
   is the key?
8. Decode the second layer. What does the final, clean payload do, step by
   step?
9. Is the payload actually dangerous? What *would* a real version do at the
   two points where this one doesn't?

**IOCs**

10. List the IOCs in the payload: any address, file path, and persistence
    command.
11. The command-and-control address isn't a single string in the payload.
    How is it written, and why? Reassemble it.
12. If you ran a plain `grep` for `http` or for a domain over the original
    `sample.py`, what would you find? What does that say about relying on
    string searches alone?

**The point**

13. Sketch the triage workflow you just used, as steps someone else could
    follow on a new sample. Where does "run it in a sandbox" fit, and what
    do you get from it that static analysis doesn't?

<details>
<summary>Hints</summary>

- 4: In Python, `exec`, `eval`, `compile`, and `__import__`; also
  `getattr`/`globals()` tricks. PowerShell: `Invoke-Expression`/`iex`,
  `-EncodedCommand`. JavaScript: `eval`, `Function()`, `atob`.
- 5: The call name tells you the encoding.
- 7: Look for `^` and a small number assigned nearby.
- 11: It's several short strings joined with `+`.

</details>

**Stretch goals**

- Do the whole thing in CyberChef instead of Python, and save the recipe.
- Add a layer to the generator in `solution/make_sample.py` (for example,
  reverse the base64, or hex-encode it) and re-triage your own sample.
- Read how real droppers chain `Invoke-Expression` with
  `-EncodedCommand`, and how defenders catch it (script block logging,
  AMSI). This sample's structure mirrors that pattern.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| Tempted to run `sample.py` to see what it does | Don't. Decode it as data. That habit is the whole lesson |
| `peel.py` prints a huge list of numbers and stops | That's the second layer (character codes); run it again with `--all`, or decode the list yourself |
| CyberChef "From Base64" gives garbage | You included the quotes or the `b64decode(` text; paste only the base64 between the quotes |
| Decoded text has odd characters | The XOR key is wrong, or you decoded a layer that wasn't base64; check which layer you're on |

## Files

| File | Purpose |
| --- | --- |
| `sample.py` | The obfuscated training sample (inert) |
| `peel.py` | Decodes common obfuscation layers statically; never runs the script |
| `solution/` | Answers, the clean payload, an IOC extractor, and the generator |
