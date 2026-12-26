# ChaiBazaar — remediation

How each weakness *should* have been built. In a real pentest, this half of the
report is what the client actually pays for.

---

### 1. Forgotten admin page (`/old-admin`)
**Problem:** legacy code left reachable in production.
**Fix:** remove dead routes before release; keep admin behind authentication and,
ideally, off the public internet (VPN / IP allow-list). Track "remove before
launch" items so they can't ship.

### 2. Username enumeration (`/team`)
**Problem:** the email pattern is also the login name, so one public page hands
attackers half of every credential.
**Fix:** you can't un-publish staff names, so **decouple the login from them** —
don't make `firstname.lastname` the username, and return the *same* "invalid
username or password" message whether or not the account exists.

### 3. Weak password (`Chai@123`)
**Problem:** a single guess logs you in.
**Fix:** enforce a password policy, **block known-breached passwords** (e.g. a
Have-I-Been-Pwned-style check), add rate-limiting / lockout on the login, and
require **MFA** for admin accounts.

### 4. Unrestricted file upload → command execution
**Problem (the big one):** the server runs uploaded content.
**Fix:**
- **Never execute uploaded files.** Treat uploads as inert data, full stop.
- Validate the real file type (magic bytes, not just the extension) and
  allow-list only what you need (e.g. `png`, `jpg`).
- Store uploads **outside the web root**, rename them to random names, and serve
  them from a separate domain with `Content-Disposition: attachment`.
- Run the app as an unprivileged user with no shell where possible.

### 5. Secrets in plaintext (`db.conf`)
**Problem:** a real password sitting in a readable file.
**Fix:** keep secrets out of the repo and off disk — use a secrets manager or
injected environment variables, restrict file permissions (`600`, owned by the
service user), and **rotate** any secret that was ever exposed.

### 6. Password reuse (DB password == root password)
**Problem:** one leaked secret unlocks everything.
**Fix:** **unique** credentials per service and per account; a compromised app
secret must not grant OS/root access. Use SSH keys instead of passwords for admin
login, and least privilege everywhere so a foothold stays a foothold.

### 7. Orders open for the wrong customer (IDOR)
**Problem:** the page checks that *someone* is logged in, not that the order is theirs.
**Fix:** check ownership on the server for every order, and answer "not found" for
an order that belongs to someone else. Hard-to-guess order numbers help, but do
not replace the check.

```python
if not order or order["owner"] != user:
    return not_found()
```

### 8. Manager page hidden, not protected (`/manager`)
**Problem:** the link is missing from the menu, but the page opens for any login.
**Fix:** check the role on the server, in the page itself, and refuse by default.
Hiding a link is design, not security.

```python
if ACCOUNTS[user]["role"] != "manager":
    return forbidden()
```

### 9. Secret coupon in the code (`BOSS100`)
**Problem:** a 100% discount was left in the source, with no limit and no expiry.
**Fix:** keep coupons in the database with a limit, an expiry date and a record of
who created them. Review code for leftovers before release, and set an alert for
orders that cost nothing.

---

**One habit fixes most of this:** least privilege + unique secrets + never trust
input. The app user should not have been able to run commands, read the DB
password, *or* reuse it to become root — any one of those controls would have
stopped the chain.
