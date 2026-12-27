# Step 5 — pillage -> root

Inside the box, **db.conf** holds the DB password in **plaintext**, and the Dockerfile **reuses the same password for root** (`chpasswd`). One `su root` -> full server (root flag). **Fix:** secrets in a vault/env; a different password for every account.

The finished code for this step lives in `../../app/server.py`. Build on the previous step.
