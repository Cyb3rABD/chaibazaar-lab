# Step 3 — forgotten /old-admin + weak password

Add a legacy **/old-admin** login (a dev TODO comment in the HTML source even points to it) protected by the weak, guessable **Chai@123**. **Fix:** remove dead login pages before launch; require a long random password with rate-limiting.

The finished code for this step lives in `../../app/server.py`. Build on the previous step.
