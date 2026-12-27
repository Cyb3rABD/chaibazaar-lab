# Step 4 — file upload -> RCE

The admin 'photo/theme' upload runs any file ending in **.chai** via `subprocess.run([...])` — so an uploaded `shell.chai` executes on the server (**RCE** -> user flag). **Fix:** never execute uploads, validate the real file type, store outside the web root.

The finished code for this step lives in `../../app/server.py`. Build on the previous step.
