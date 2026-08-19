# Developer docs

Single-person project (Professor Coleman): push and pull directly on `main`.
The previous system is tagged `v1-legacy`.

## Current step

**Step 5 — Token and script.** Faculty view is in place. Students generate a
show-once token at the bottom of the homepage and download `register_ip.sh`
with curl (`GET /register_ip.sh`). Bearer POST `/api/ip` upserts a record.
Set `ADMIN_EMAILS` in `.env` (see [oauth-setup.md](oauth-setup.md)).

Google sign-in: [oauth-setup.md](oauth-setup.md). Nginx: [nginx.md](nginx.md).

The SQLite file is `database/dns.db` (gitignored). New tables (`users`,
`domains`, `api_tokens`) sit alongside any leftover v1 tables; we do not
migrate old rows.

After a login you can confirm the row:

```
sqlite3 database/dns.db "SELECT id, email, username FROM users;"
```

## Dev setup

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file:

```
DOMAIN_SUFFIX=moraviancs.click
SECRET_KEY=generate-a-long-random-string
GOOGLE_CLIENT_ID=....apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=...
ADMIN_EMAILS=you@moravian.edu
```

`ADMIN_EMAILS` is a comma-separated list of campus emails that get the
faculty view (everyone else's hostnames, with delete). Extra faculty later
means adding another email here, not a UI. Set the same key in production.

See [oauth-setup.md](oauth-setup.md) for how to create the Google client and
production env vars. See [nginx.md](nginx.md) to put the app on
`awsdns.moraviancs.click`.

Run locally:

```
python app.py
```

The app listens on port 8000. Production gunicorn still calls `app:launch()`
(`flask.service` is unchanged).

Run tests:

```
pytest
```

## Rebuild steps

Verify each step in **dev** (`python app.py`) and **prod**
(`https://awsdns.moraviancs.click`) before starting the next one.
Working on `main` and deploying a half-built site is expected.

### Step 0 — Placeholder that deploys

Bare Flask SSR homepage. No Route53, no database, no OAuth. `DOMAIN_SUFFIX`
is still required so the existing `.env` keeps working. `launch()` still
returns the Flask app for gunicorn.

- [x] Dev: `python app.py` → page loads; `pytest` passes.
- [x] Prod: deploy, open the site, confirm the placeholder (systemd,
      reverse proxy). Originally verified at `/awsdns/` on webapps.

### Step 1 — Google OAuth

Login / callback / logout. Session cookie. Reject non-`@moravian.edu`.
Username = email local-part with `.` replaced by `-`.

- [x] Dev: OAuth client for `http://localhost:8000/auth/callback`. Sign in,
      sign out, confirm a non-Moravian account is rejected.
- [x] Prod: `OAUTH_REDIRECT_URI` and Google console URI
      `https://awsdns.moraviancs.click/auth/callback`. Sign in on the
      deployed site **before** building domain CRUD.

### Step 2 — Data model (no Route53)

SQLite: users, domains, API token hashes (empty until Generate). FQDN is
`{username}.{zone}` or `{prefix}.{username}.{zone}`. Cap 5. Reserved prefixes.

- [x] Dev: login creates a `users` row; username sanitization has a unit test.
- [x] Prod: login still works; a row appears in the server DB. No DNS changes.

### Step 3 — Student pages against the DB only

SSR list / add / change IP / delete. Optional prefix. No AWS.

- [x] Dev: add primary, add `db.…`, hit cap 5, delete, change IP. Refresh: still there.
- [x] Prod: same clicks on your account.

### Step 4 — Route53

UPSERT on add/change IP; DELETE on delete. IAM is already documented in
[iam-role-setup.md](iam-role-setup.md) (`ChangeResourceRecordSets` covers delete).

- [x] Dev: create a record, `dig` it, change IP, delete, confirm it goes away
      after TTL.
- [x] Prod: same with one record you will delete.

### Step 5 — Faculty, token, script

Faculty page if the email is in `ADMIN_EMAILS` (extra faculty later = env var,
no UI). Token blank until Generate; plaintext shown once; hash stored;
Generate again rotates. Script POST (Bearer + prefix/IP). Restore
`register_ip.sh`. No delete via token.

- [ ] Dev: generate token, run script, faculty sees your rows; rotate invalidates
      the old token.
- [ ] Prod: same once, then delete the test record.

### Step 6 — Student docs and cutover

Write [student-guide.md](student-guide.md) from the actual screens. Wipe leftover
v1 DB rows if any remain.

- [ ] Prod: student guide matches the live site.

## Out of scope (this rebuild)

- Per-course rosters and dashboards
- Student-chosen base names (username is fixed)
- Public class-wide dashboard
- Auto-expiry of records
- Admin-user management UI
- The uncommitted `/api/v1` OpenAPI spec
