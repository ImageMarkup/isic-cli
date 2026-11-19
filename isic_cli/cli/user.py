from __future__ import annotations

import dataclasses
import json
import os
import sys
from typing import TYPE_CHECKING
import webbrowser

import click
from resonant_cli_oauth_client.client import TokenResponseError

if TYPE_CHECKING:
    from isic_cli.cli.context import IsicContext


def _can_open_browser() -> bool:
    # macOS and Windows always have a graphical browser. On other platforms, webbrowser falls
    # back to text-mode browsers (lynx, w3m) when there's no display, which would take over the
    # terminal while the login is pending.
    if sys.platform in {"darwin", "win32"}:
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


@click.group(short_help="Manage authentication with the ISIC Archive.")
@click.pass_obj
def user(ctx):
    pass


@user.command()
@click.pass_obj
def login(obj: IsicContext):
    """Login to the ISIC Archive."""
    if obj.user:
        click.echo(f'Hello {obj.user["email"]}!')
        return

    authorization = obj.oauth.initialize_login_flow()
    if authorization.verification_uri_complete:
        verification_url = authorization.verification_uri_complete
        instruction = "confirm the code shown is"
        # shown the same way the archive displays it for confirmation
        code = (
            click.style(authorization.user_code[:4], bold=True)
            + click.style("-", dim=True)
            + click.style(authorization.user_code[4:], bold=True)
        )
    else:
        verification_url = authorization.verification_uri
        instruction = "enter the code"
        code = click.style(authorization.user_code, bold=True)

    click.echo(f"Visit {verification_url} in a browser and {instruction}: {code}")
    if _can_open_browser():
        webbrowser.open(verification_url)
    click.echo("Waiting for the login to be approved...")

    result = obj.oauth.wait_for_completion(authorization)
    if isinstance(result, TokenResponseError):
        if result.error == "expired_token":
            click.secho("Logging in timed out. Please try again.", fg="red")
        else:
            click.secho("The login was denied.", fg="red")
        sys.exit(1)

    click.secho("Success!", fg="green")


@user.command()
@click.pass_obj
def logout(obj: IsicContext):
    """Logout of the ISIC Archive."""
    if not obj.oauth.logout():
        click.secho("The ISIC Archive couldn't revoke the login, please try again.", fg="red")
        sys.exit(1)


@user.command(hidden=True)
@click.pass_obj
def print_token(obj: IsicContext):
    obj.oauth._load()  # noqa: SLF001
    token = obj.oauth._token  # noqa: SLF001
    click.echo(json.dumps(dataclasses.asdict(token) if token else None, indent=4, default=str))
