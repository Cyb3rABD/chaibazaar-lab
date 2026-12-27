# Step 6 — IDOR, hidden /manager, secret coupon

Three more: **/order/<n>** shows other customers' orders (IDOR, only a login check, no owner check); **/manager** is hidden but not auth-protected; coupon **BOSS100** is hardcoded in the source for a 100% discount. **Fix:** check the owner; real authorization not hiding; coupons from the database.

The finished code for this step lives in `../../app/server.py`. Build on the previous step.
