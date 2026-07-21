# DeepTutor for SurplusToken

This branch adds multi-user bring-your-own-key support for a managed
SurplusToken deployment.

## Runtime contract

- The administrator owns the model catalog and grants models to users.
- Each regular user connects a personal SurplusToken API key from
  `Settings > Models > LLM`.
- The API base is controlled by the deployment and defaults to
  `https://surplustoken.com/v1`; users cannot change it.
- The backend validates a key against `GET /v1/models` before saving it.
- Keys are encrypted at rest with a key derived from DeepTutor's persistent
  `data/system/auth/auth_secret`. API responses expose only connection state
  and the last four key characters.
- Regular-user LLM configuration and clients bypass process-wide caches, so a
  user's key cannot fall back to the administrator key or leak into another
  user's request.

This branch keeps DeepTutor's own local username/password authentication. It
does not proxy SurplusToken account passwords. Account-level SSO should be
implemented later as a signed authorization flow between the two services.

## Server setup

Start the customized image on a loopback-only host port:

```bash
docker compose -f docker-compose.surplustoken.yml up -d --build
```

On first boot, edit the generated `data/user/settings/auth.json` and
`data/user/settings/system.json`:

```json
{
  "enabled": true,
  "cookie_secure": true
}
```

```json
{
  "cors_origins": ["https://deeptutor.surplustoken.com"],
  "sandbox_allow_subprocess": false
}
```

Restart the container, register the first administrator at `/register`, then:

1. Add a `Custom (OpenAI API)` LLM profile and the SurplusToken model names.
2. Create regular users from `/admin/users`.
3. Grant the required models to each user.
4. Have each user sign in and connect their own key from the LLM settings page.

The API address can be overridden by the operator only:

```bash
DEEPTUTOR_SURPLUS_TOKEN_BASE_URL=https://surplustoken.com/v1 \
  docker compose -f docker-compose.surplustoken.yml up -d
```

For Caddy, proxy only the frontend port:

```caddyfile
deeptutor.surplustoken.com {
    tls {
        dns cloudflare {env.CLOUDFLARE_API_TOKEN}
    }
    encode zstd gzip
    reverse_proxy 127.0.0.1:13782
}
```

Back up the complete `data/` directory. Losing `auth_secret` makes existing
encrypted user API keys undecryptable, which intentionally requires users to
connect their keys again.

