# Build steps — how ChaiBazaar was built (and made vulnerable)

This is the **build-along** companion to the ExploiitLab video
*"ChaiBazaar — banayi, phir hack ki"*. The main lab (`app/server.py`) is the
finished thing; here we build it up **one folder at a time** so you can
reproduce it yourself. Every weakness is **on purpose** — localhost only.

Each step shows: **what we add → the deliberate mistake (RED) → the fix (GREEN)**.

| Step | Folder | Add | Mistake | Fix |
|--|--|--|--|--|
| 1 | `01-base-website` | a pure-Python site on `127.0.0.1:8080` | — | — |
| 2 | `02-team-username-leak` | `/team` page | email pattern `firstname.lastname` leaks usernames | don't expose the pattern / separate the login id |
| 3 | `03-old-admin-weak-pass` | legacy `/old-admin` login | forgotten page + weak password `Chai@123` | remove it before launch; long random password + rate-limit |
| 4 | `04-file-upload-rce` | admin "photo/theme" upload | a `.chai` upload is **run** by the server → RCE | never execute uploads; check real type; store outside webroot |
| 5 | `05-pillage-root` | `db.conf` + Docker root | DB password in **plaintext**, **reused** as root | secrets in a vault/env; a different password everywhere |
| 6 | `06-idor-manager-coupon` | orders, `/manager`, coupons | IDOR `/order/<n>`, hidden-not-protected `/manager`, hardcoded coupon `BOSS100` | check owner; real auth, not hiding; coupons from DB |
| 7 | `07-docker` | `Dockerfile` + `docker-compose.yml` | — | bind the port to **127.0.0.1 only** (our early build listened on 0.0.0.0 — all interfaces — that was our real mistake) |
| 8 | `08-fixes` | the patched version | — | see `../fixes/REMEDIATION.md` |

> The 9 weaknesses, the attack path and the fixes are documented in the repo
> root `README.md`, `solution/WALKTHROUGH.md` and `fixes/REMEDIATION.md`.
> Each step folder below points to the exact code in `app/server.py`.
