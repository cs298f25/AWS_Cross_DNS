# Google OAuth setup

The app signs students in with Google and only accepts `@moravian.edu`
accounts. Google's `hd=moravian.edu` parameter is a hint; the server also
checks the email domain and that Google marked the address verified.

Production URL: `https://awsdns.moraviancs.click` (nginx and certificates:
[nginx.md](nginx.md)).

## Create the OAuth client

1. In [Google Cloud Console](https://console.cloud.google.com/), open (or
   create) a project.
2. APIs & Services → OAuth consent screen.
   - If this project is in the campus Google Workspace, choose **Internal**
     so only Moravian accounts can start login.
   - If the project is personal, choose **External** and keep the server-side
     `@moravian.edu` check (the app already does this).
3. APIs & Services → Credentials → Create credentials → OAuth client ID →
   **Web application**.
4. Authorized JavaScript origins:
   - `http://localhost:8000`
   - `https://awsdns.moraviancs.click`
5. Authorized redirect URIs:
   - `http://localhost:8000/auth/callback`
   - `https://awsdns.moraviancs.click/auth/callback`
6. Copy the client ID and client secret.

You can leave the old `https://webapps.cs.moravian.edu/awsdns/...` URIs in
the client until that path is redirected, then remove them.

## Environment variables

Local and production use the same `.env` keys (never commit this file).
Only the values differ.

```
DOMAIN_SUFFIX=moraviancs.click
SECRET_KEY=generate-a-long-random-string
GOOGLE_CLIENT_ID=....apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=...
OAUTH_REDIRECT_URI=http://localhost:8000/auth/callback
```

In production, set `OAUTH_REDIRECT_URI` to
`https://awsdns.moraviancs.click/auth/callback`. Use a different `SECRET_KEY`
than on your laptop. The Google client ID and secret can be the same pair in
both files.

`OAUTH_REDIRECT_URI` must match a redirect URI in the Google client
**exactly**. Do not add a trailing slash.

Generate a secret key:

```
python3 -c "import secrets; print(secrets.token_hex(32))"
```

### Optional production keys

Login works without these if `OAUTH_REDIRECT_URI` is set. They are extra
hardening behind nginx.

```
SESSION_COOKIE_SECURE=1
PROXY_FIX=1
ADMIN_EMAILS=you@moravian.edu
```

- `SESSION_COOKIE_SECURE=1` — the session cookie is only sent over HTTPS.
  Leave this unset on localhost (`http://localhost:8000`) or the browser
  will not send the cookie and you will appear signed out.
- `PROXY_FIX=1` — Flask trusts `X-Forwarded-Proto` / `X-Forwarded-Host`
  from nginx so it knows the public URL is `https://awsdns.moraviancs.click`.
  `deploy/awsdns.conf` already sends those headers. Needed if Flask ever
  builds an absolute URL itself; the explicit `OAUTH_REDIRECT_URI` covers
  the Google callback.
- `ADMIN_EMAILS` — comma-separated campus emails that see a muted **faculty view**
  / **student view** toggle (everyone else's hostnames, with delete). Extra faculty later means
  adding another email here, not a UI. You can set this in local `.env` too.


## Verify

**Dev:** `python app.py` → Sign in with Google → you see your name, email, and
`{username}.moraviancs.click` → Sign out. A non-Moravian Google account must
be rejected with a flash message.

**Prod:** After deploy, the same flow at
`https://awsdns.moraviancs.click`. If Google shows a redirect_uri mismatch,
the URI in the Cloud Console does not match `OAUTH_REDIRECT_URI`.
