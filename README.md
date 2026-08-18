# AWS_Cross_DNS

Students in AWS Academy cannot use Route53. This app lets them register an
Elastic IP as a subdomain of the department zone `moraviancs.click`, so they
have a stable hostname for CI/CD and HTTPS (Let's Encrypt).

Each student gets `{username}.moraviancs.click`, where `username` comes from
their `@moravian.edu` Google account (dots in the local-part become dashes).
They may add up to four extra names of the form
`{prefix}.{username}.moraviancs.click` (five records total).

The site: [https://webapps.cs.moravian.edu/awsdns/](https://webapps.cs.moravian.edu/awsdns/)

This is a rebuild. The previous token-and-script system is tagged `v1-legacy`.
See [docs/developers.md](docs/developers.md) for the step-by-step plan and
[docs/oauth-setup.md](docs/oauth-setup.md) for Google sign-in.
