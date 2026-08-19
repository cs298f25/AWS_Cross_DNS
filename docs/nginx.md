# Production nginx

The app process runs on **webapps.cs.moravian.edu**. Users reach it as
**https://awsdns.moraviancs.click**. Nginx on webapps accepts TLS for that
name and forwards the request to the app.

## 1. DNS

Make `awsdns.moraviancs.click` resolve to the IP of
`webapps.cs.moravian.edu` (A record for `awsdns` in the `moraviancs.click`
zone). This name is for the server, not a student registration.

```
dig +short awsdns.moraviancs.click
dig +short webapps.cs.moravian.edu
```

Those two should return the same address before you request a certificate.

## 2. Certificate

Issue the Let's Encrypt certificate **before** adding any nginx site file
for this hostname. A TLS server block that points at missing cert files
will make `nginx -t` fail, and then `certbot --nginx` cannot run.

On webapps, after DNS answers:

```
sudo certbot certonly --nginx -d awsdns.moraviancs.click
```

## 3. Nginx site config

Copy the repo file into nginx's `conf.d` directory so nginx knows how to
handle traffic for `awsdns.moraviancs.click`:

```
sudo cp deploy/awsdns.conf /etc/nginx/conf.d/awsdns.conf
```

## 4. Reload nginx

```
sudo nginx -t
sudo systemctl reload nginx
```

`nginx -t` checks the config. `reload` applies it without dropping other
sites on this box.
