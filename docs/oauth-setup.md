# Google OAuth setup

The app signs students in with Google and only accepts `@moravian.edu`
accounts. Google's `hd=moravian.edu` parameter is a hint; the server also
checks the email domain and that Google marked the address verified.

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
   - `https://webapps.cs.moravian.edu`
5. Authorized redirect URIs:
   - `http://localhost:8000/auth/callback`
   - `https://webapps.cs.moravian.edu/awsdns/auth/callback`
6. Copy the client ID and client secret.

## Environment variables

Add these to `.env` (never commit this file).

### Local

```
DOMAIN_SUFFIX=moraviancs.click
SECRET_KEY=generate-a-long-random-string
GOOGLE_CLIENT_ID=....apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=...
```

Generate a secret key:

```
python3 -c "import secrets; print(secrets.token_hex(32))"
```

### Production

Same as local, plus values that keep login under `/awsdns` (the reverse proxy
strips that prefix before Flask sees the request):

```
PUBLIC_URL_PREFIX=/awsdns
SESSION_COOKIE_PATH=/awsdns
SESSION_COOKIE_SECURE=1
PROXY_FIX=1
OAUTH_REDIRECT_URI=https://webapps.cs.moravian.edu/awsdns/auth/callback
```

`OAUTH_REDIRECT_URI` must match the production redirect URI in the Google
client **exactly**. Do not add a trailing slash.

If the proxy already sends `X-Forwarded-Proto`, `X-Forwarded-Host`, and
`X-Forwarded-Prefix`, `PROXY_FIX=1` lets Flask trust those headers. The
explicit `OAUTH_REDIRECT_URI` is still the reliable source of truth.

## Verify

**Dev:** `python app.py` → Sign in with Google → you see your name, email, and
`{username}.moraviancs.click` → Sign out. A non-Moravian Google account must
be rejected with a flash message.

**Prod:** After deploy, the same flow at
`https://webapps.cs.moravian.edu/awsdns/`. If Google shows a redirect_uri
mismatch, the URI in the Cloud Console does not match `OAUTH_REDIRECT_URI`.
