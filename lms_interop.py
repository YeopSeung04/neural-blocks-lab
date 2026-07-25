from urllib.parse import urljoin

import httpx

from config_secrets import SecretConfigurationError, config_value
from federation import FederationError, validate_service_url


def platform_name(provider):
    value = f"{provider.get('name', '')} {provider.get('issuer', '')}".lower()
    if "canvas" in value or "instructure" in value:
        return "Canvas"
    if "moodle" in value:
        return "Moodle"
    if "blackboard" in value:
        return "Blackboard"
    return "Generic LTI"


def result(name, status, detail):
    return {"name": name, "status": status, "detail": detail}


def endpoint_check(name, value):
    if not value:
        return result(name, "fail", "Endpoint is not configured")
    try:
        validate_service_url(value)
    except FederationError as error:
        return result(name, "fail", error.message)
    return result(name, "pass", "URL format is valid")


def secret_available(name):
    if not name:
        return False
    try:
        return bool(config_value(name))
    except SecretConfigurationError:
        return False


def credential_checks(provider):
    checks = []
    client_secret_env = provider.get("client_secret_env")
    private_key_env = provider.get("private_key_env")
    if provider.get("kind") == "oidc":
        if client_secret_env:
            available = secret_available(client_secret_env)
            checks.append(result(
                "OIDC client secret",
                "pass" if available else "fail",
                (
                    f"{client_secret_env} is available"
                    if available
                    else f"{client_secret_env} is missing"
                ),
            ))
        else:
            checks.append(result(
                "OIDC client secret",
                "warning",
                "No client secret is configured; public-client behavior is assumed",
            ))
        return checks

    auth_method = provider.get("service_token_auth_method") or "client_secret_basic"
    if auth_method == "private_key_jwt":
        value = secret_available(private_key_env)
        checks.append(result(
            "LTI private key",
            "pass" if value else "fail",
            (
                f"{private_key_env} is available"
                if value
                else "Private key secret is missing"
            ),
        ))
        checks.append(result(
            "LTI private key ID",
            "pass" if provider.get("private_key_kid") else "fail",
            (
                provider.get("private_key_kid")
                or "Private key ID is not configured"
            ),
        ))
    else:
        value = secret_available(client_secret_env)
        checks.append(result(
            "LTI client secret",
            "pass" if value else "fail",
            (
                f"{client_secret_env} is available"
                if value
                else "Client secret is missing"
            ),
        ))
    return checks


def check_identity_provider(provider, base_url, client=None):
    checks = [
        endpoint_check("Issuer", provider.get("issuer")),
        endpoint_check(
            "Authorization endpoint",
            provider.get("authorization_endpoint"),
        ),
        endpoint_check("JWKS URI", provider.get("jwks_uri")),
    ]
    if provider.get("token_endpoint"):
        checks.append(endpoint_check(
            "Token endpoint",
            provider.get("token_endpoint"),
        ))
    checks.extend(credential_checks(provider))

    owns_client = client is None
    client = client or httpx.Client(
        timeout=8,
        follow_redirects=True,
        headers={"Accept": "application/json"},
    )
    try:
        try:
            response = client.get(provider["jwks_uri"])
            response.raise_for_status()
            payload = response.json()
            keys = payload.get("keys") if isinstance(payload, dict) else None
            valid_keys = [
                key
                for key in keys or []
                if isinstance(key, dict) and key.get("kty")
            ]
            checks.append(result(
                "JWKS fetch",
                "pass" if valid_keys else "fail",
                (
                    f"{len(valid_keys)} public keys received"
                    if valid_keys
                    else "JWKS response does not contain usable keys"
                ),
            ))
        except (httpx.HTTPError, ValueError, TypeError, KeyError) as error:
            checks.append(result(
                "JWKS fetch",
                "fail",
                f"JWKS request failed: {type(error).__name__}",
            ))

        discovery_url = urljoin(
            provider["issuer"].rstrip("/") + "/",
            ".well-known/openid-configuration",
        )
        try:
            discovery = client.get(discovery_url)
            if discovery.status_code == 200:
                payload = discovery.json()
                matched = payload.get("issuer", "").rstrip("/") == provider[
                    "issuer"
                ].rstrip("/")
                checks.append(result(
                    "OIDC discovery",
                    "pass" if matched else "warning",
                    (
                        "Discovery issuer matches"
                        if matched
                        else "Discovery document was found but issuer differs"
                    ),
                ))
            else:
                checks.append(result(
                    "OIDC discovery",
                    "warning",
                    f"Discovery endpoint returned HTTP {discovery.status_code}",
                ))
        except (httpx.HTTPError, ValueError, TypeError):
            checks.append(result(
                "OIDC discovery",
                "warning",
                "Discovery endpoint is unavailable; manual endpoints remain in use",
            ))
    finally:
        if owns_client:
            client.close()

    base_url = base_url.rstrip("/")
    return {
        "platform": platform_name(provider),
        "providerId": provider["id"],
        "providerName": provider["name"],
        "ready": all(item["status"] != "fail" for item in checks),
        "checks": checks,
        "toolConfiguration": {
            "oidcLoginInitiationUrl": f"{base_url}/api/auth/lti/login",
            "launchRedirectUri": f"{base_url}/api/auth/lti/launch",
            "targetLinkUri": f"{base_url}/",
            "oidcCallbackUrl": f"{base_url}/api/auth/oidc/callback",
        },
    }
