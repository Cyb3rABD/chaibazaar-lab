# One company, three tests: black, grey and white box

Test the same lab three times. Only one thing changes: **how much the client
tells you before you start.** Keep to one box at a time, and write down what you
found before you move to the next.

| Round | What the client gives you | What you may read |
|---|---|---|
| 1. Black box | Only the address, `http://127.0.0.1:8080` | Nothing in this repo except the README |
| 2. Grey box | The logins and the page list below | This page |
| 3. White box | The full source code | `app/server.py`, `app/data/config/db.conf`, `Dockerfile` |

## Grey box handout (from the client)

| Login | Password | Role |
|---|---|---|
| `asha.verma` | `asha-test-1` | Customer |
| `dev.patel` | `dev-test-2` | Customer |
| `imran.qureshi` | `staff-test-3` | Staff |

Pages behind the login: `/login`, `/orders`, `/order/<number>`, `/manager`
(managers only).

Two customers with the **same** role are on purpose. With only one, you cannot
show that one customer can read another customer's order.

## Questions to answer in each round

1. **Black box:** what can a stranger reach? How long did it take to find it?
2. **Grey box:** can Asha read Dev's order? Can staff open the manager page?
3. **White box:** which weakness would you almost never find from outside?

## Flags

| Round | Flags |
|---|---|
| Black box | User flag, root flag (root needs the Docker version) |
| Grey box | Another customer's order, the manager page |
| White box | The coupon |

Finished? Compare your three lists. A black box test that finds little means "not
found from outside in this time". It does not mean "safe".
