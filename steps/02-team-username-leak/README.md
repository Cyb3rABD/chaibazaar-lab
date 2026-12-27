# Step 2 — /team username leak

Add a public **/team** page. The emails follow **firstname.lastname** — so `rahul.sharma@chaibazaar.example` quietly hands an attacker the username `rahul.sharma`. **Fix:** keep the login id separate from a public, guessable pattern.

The finished code for this step lives in `../../app/server.py`. Build on the previous step.
