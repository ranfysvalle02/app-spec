# Veterinary Clinic

A comprehensive application for managing pet owners, their pets (patients), and all associated appointments within a veterinary clinic.

A **static single-page app** — no backend, no database, no server to run.
It is one `index.html` file that uses [m-stash](https://m-stash.com) for
sign-in and per-user storage. Open it in a browser or host it anywhere that
serves static files.

## 1. Create an m-stash app

1. Sign in at [https://m-stash.com](https://m-stash.com) and create an app.
2. Copy its **publishable key** — it starts with `pk_`.
3. Add the origin where this page will be served to the app's
   **Allowed browser origins** (for local testing that is usually
   `http://localhost:8000`). Requests from any other origin are rejected.

> **Never** paste a secret `sk_` key into this app. Secret keys are
> server-only; the page will refuse them. Only the publishable `pk_` key
> belongs in browser code.

## 2. Run it

Any static file server works. For example:

```bash
python3 -m http.server 8000
# then open http://localhost:8000
```

On first load the app shows a one-time **setup screen**. Paste your `pk_` key
(and the m-stash API URL if you are not using `https://m-stash.com`). The key
is stored in this browser's `localStorage` under
`appspec:vet-clinic:mstash-key` — it is not baked into the file.

Prefer to bake the key in? Replace `pk_REPLACE_ME` in `index.html` with
your `pk_` key and the setup screen is skipped.

## 3. Sign in

Create an account (email, username, 12+ character password) or sign in. Your
data is stored privately in your own m-stash space and is visible only to you.
After signing in, a banner offers to load sample data so you can explore the
app immediately.

## Data model

| Entity | Stored as m-stash type |
| --- | --- |
| Owner | `vet-clinic-owners` |
| Patient | `vet-clinic-patients` |
| Appointment | `vet-clinic-appointments` |

Each record is one private `me.*` document: the entity's fields live under the
record's `data`, keyed by a generated `slug`.

## Notes & limitations

- **No server-side roles.** m-stash gives each signed-in user their own private
  storage; the role rules in the AppSpec are not enforced here. For shared data
  or role-based access, use the `python-fastapi` or `typescript-express` stack.
- **Per-user data.** Every account sees only its own records.
- If a Content-Security-Policy is applied by your host, allow the m-stash
  origin in `script-src` and `connect-src` so the client can load and connect.
