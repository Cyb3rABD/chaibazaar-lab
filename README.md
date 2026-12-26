# ☕ ChaiBazaar — an intentionally vulnerable practice lab

> **FAKE company. VULNERABLE BY DESIGN. Localhost only.**
> ChaiBazaar is a made-up online chai store built purely for learning offensive
> security. It is *supposed* to be hackable. **Never deploy it, never expose it to
> a network or the internet, and only run it against your own machine.**

Built by **[ExploiitLab](https://www.youtube.com/@ExploiitLab)** — I learn the
HTB CPTS path and teach it in easy Hinglish on YouTube. This lab is the hands-on
companion to the "Pentesting ka poora process" lesson: you *watch* the 8 stages,
then you *do* them here yourself.

No real target. No HTB/THM content. No flags from any real platform. Just the
same boring mistakes real companies actually make, wired into one small app.

---

## What you'll practise

A full, tiny engagement from recon to root, in the order a real pentest runs:

| Stage | What you do | The mistake you abuse |
|------:|-------------|-----------------------|
| 1 | Recon / OSINT | A job post leaks the tech stack; a dev comment leaks a hidden page |
| 2 | Enumeration | `/old-admin` left behind; `/team` leaks a username pattern |
| 3 | Footprinting | The login is legacy and forgotten |
| 4 | Exploitation | A **weak password** + an **unrestricted file upload → command execution** |
| 5 | Post-exploitation (pillaging) | A **database password stored in plaintext** |
| 6 | Privilege escalation | **Password reuse** — the DB password is also the root password |

Two flags prove your progress: a **user flag** (after the web foothold) and a
**root flag** (after you escalate).

---

## Run it

### Option A — Docker (recommended, one command)

```bash
docker compose up --build
```

Then open **http://127.0.0.1:8080**. The port is bound to `127.0.0.1` only, so
the vulnerable app is never reachable from your network. Stop with `Ctrl+C`.

In Docker you get the **full** lab, including the real privilege-escalation step
(`su root` with the reused password).

### Option B — plain Python (no Docker, for a quick look)

```bash
python3 app/server.py
```

Needs only Python 3.8+ and the standard library — nothing to install. This runs
the website and the web foothold (stages 1–5). The root escalation (stage 6)
needs the Docker version, because it is an operating-system step.

---

## Your mission

1. Browse the site like a visitor. **Read the page source.** Check `robots.txt`.
2. Find the forgotten login page and the username hiding in plain sight.
3. Get in. (The password is a classic weak one — the kind a scanner's wordlist
   has on line 1.)
4. Turn the "upload a photo" feature into command execution.
5. Once you have a foothold, *look around* — find the plaintext database password.
6. Try that password where it shouldn't work. Grab the root flag.

Stuck? There are graded hints in **[solution/WALKTHROUGH.md](solution/WALKTHROUGH.md)**
(spoilers — try on your own first).

## After you break it, learn to fix it

Breaking in is half the job. **[fixes/REMEDIATION.md](fixes/REMEDIATION.md)**
shows how each weakness should have been built, the way you'd write it in a real
pentest report. That is the difference between a script kiddie and a pentester.

---

## Rules of engagement (yes, even for a lab)

- Run it **only** on your own computer, against `127.0.0.1`.
- **Do not** take anything you learn here and point it at a system you don't own
  or don't have **written** permission to test. That's the whole ethic of CPTS.
- This repo ships **no** real credentials, company data, or copyrighted course
  material. ChaiBazaar is fiction.

## License

MIT — see [LICENSE](LICENSE). Educational use. The author takes no responsibility
for misuse; you are responsible for how you use what you learn.
