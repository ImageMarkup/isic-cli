from __future__ import annotations

import pytest
from resonant_cli_oauth_client.client import AuthorizationResponse, TokenResponseError

from isic_cli.oauth import IsicOAuthClient


@pytest.fixture()
def authorization_response():
    return AuthorizationResponse(
        device_code="device-code",
        user_code="ABCDEFGH",
        verification_uri="https://api.isic-archive.test/oauth/device/",
        verification_uri_complete="https://api.isic-archive.test/oauth/device/?user_code=ABCDEFGH",
        expires_in=1800,
        interval=5,
    )


@pytest.mark.usefixtures("_isolated_filesystem", "_mock_user")
def test_user_login_logged_in(cli_run):
    result = cli_run(["user", "login"])
    assert result.exit_code == 0
    assert "Hello" in result.output


@pytest.mark.usefixtures("_isolated_filesystem")
def test_user_login_device_flow(cli_run, mocker, authorization_response):
    mocker.patch.object(
        IsicOAuthClient, "initialize_login_flow", return_value=authorization_response
    )
    mock_wait = mocker.patch.object(
        IsicOAuthClient, "wait_for_completion", return_value={"Authorization": "Bearer token"}
    )
    mock_open = mocker.patch("isic_cli.cli.user.webbrowser.open")

    result = cli_run(["user", "login"], env={"DISPLAY": ":0"})

    assert result.exit_code == 0, result.output
    assert authorization_response.verification_uri_complete in result.output
    code = authorization_response.user_code
    assert f"confirm the code shown is: {code[:4]}-{code[4:]}" in result.output
    assert "Success" in result.output
    mock_wait.assert_called_once_with(authorization_response)
    mock_open.assert_called_once_with(authorization_response.verification_uri_complete)


@pytest.mark.usefixtures("_isolated_filesystem")
@pytest.mark.parametrize(
    ("error", "message"),
    [("expired_token", "Logging in timed out"), ("access_denied", "The login was denied")],
)
def test_user_login_device_flow_failure(cli_run, mocker, authorization_response, error, message):
    mocker.patch.object(
        IsicOAuthClient, "initialize_login_flow", return_value=authorization_response
    )
    mocker.patch.object(
        IsicOAuthClient, "wait_for_completion", return_value=TokenResponseError(error=error)
    )

    mocker.patch("isic_cli.cli.user.webbrowser.open")

    result = cli_run(["user", "login"])

    assert result.exit_code == 1
    assert message in result.output
