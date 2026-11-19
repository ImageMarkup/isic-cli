from __future__ import annotations

from functools import cache
import logging

from resonant_cli_oauth_client import ResonantCliOAuthClient
from resonant_cli_oauth_client.client import AuthHeaders, OpenIDConfig

logger = logging.getLogger("isic_cli")


class IsicOAuthClient(ResonantCliOAuthClient):
    """
    An OAuth client for the ISIC Archive.

    The endpoints can't be discovered from the ISIC Archive, so they are derived from the
    layout of the oauth URL instead.
    """

    @cache  # noqa: B019
    def _get_openid_config(self) -> OpenIDConfig:
        return OpenIDConfig(
            device_authorization_endpoint=f"{self.oauth_url}/device-authorization/",
            token_endpoint=f"{self.oauth_url}/token/",
            userinfo_endpoint=f"{self.oauth_url}/userinfo/",
            revocation_endpoint=f"{self.oauth_url}/revoke_token/",
        )

    def maybe_restore_login(self) -> AuthHeaders | None:
        # Temporary: the upstream implementation logs out when refreshing fails but goes on to
        # use the in-memory token afterwards, which crashes once the token has been cleared by
        # this logout() (or once the upstream fix clears it). Override it until the upstream
        # fix lands in kitware-resonant/resonant-cli-oauth-client.
        self._load()

        if self._token and self._token.is_expired:
            try:
                self.refresh_token()
            except Exception as e:  # noqa: BLE001
                logger.debug("failed to refresh the saved login: %s", e)
                self.logout()

        return self.auth_headers

    def logout(self) -> bool:
        logged_out = super().logout()
        # The base implementation deletes the on-disk token and returns, but leaves the
        # in-memory token set, so auth_headers would keep yielding the dead credentials.
        # Clear it; the file remains on disk if the revocation failed so the login can be
        # retried.
        self._token = None
        return logged_out


def get_oauth_client(
    oauth_url: str = "https://api.isic-archive.com/oauth",
    client_id: str = "RpCzc4hFjv5gOJdM2DM2nBdokOviOh5ne63Tpn7Q",
) -> IsicOAuthClient:
    # The scope has to be explicit: the ISIC Archive rejects an empty scope parameter as
    # invalid_scope, whereas an omitted one would fall back to the application's defaults.
    return IsicOAuthClient(oauth_url, client_id, scopes=["identity"])
