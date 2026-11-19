from __future__ import annotations

from pathlib import Path
import re
import sys

import pytest
from pytest_lazy_fixtures import lf


@pytest.fixture()
def _mock_image_metadata(mocker):
    mocker.patch("isic_cli.cli.metadata.get_num_images", return_value=2)
    mocker.patch(
        "isic_cli.cli.metadata.get_images",
        return_value=iter(
            [
                {
                    "isic_id": "ISIC_0000000",
                    "attribution": "\U00001f600 Foo",
                    "copyright_license": "CC-0",
                    "metadata": {
                        "acquisition": {},
                        "clinical": {"sex": "male", "diagnosis": "melanoma"},
                    },
                },
                {
                    "isic_id": "ISIC_0000001",
                    "attribution": "\U00001f600 Bar",
                    "copyright_license": "CC-BY-NC",
                    "metadata": {
                        "acquisition": {},
                        "clinical": {"sex": "female", "diagnosis": "nevus"},
                    },
                },
            ]
        ),
    )


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig"], ids=["no_bom", "bom"])
def test_metadata_validate(runner, cli_run, encoding):
    with runner.isolated_filesystem():
        Path("foo.csv").write_text("diagnosis,sex\nfoo,bar", encoding=encoding)

        result = cli_run(["metadata", "validate", "foo.csv"])

    assert result.exit_code == 1, result.exception
    assert re.search(r"Unsupported value for diagnosis: 'foo'.", result.output), result.output
    assert re.search(r"sex.*Input should be 'male' or 'female'", result.output), result.output


def test_metadata_validate_lesions_patients(runner, cli_run):
    with runner.isolated_filesystem():
        with Path("foo.csv").open("w") as f:
            f.write("lesion_id,patient_id\nl1,p1\nl1,p2")

        result = cli_run(["metadata", "validate", "foo.csv"])

    assert result.exit_code == 1, result.exception
    assert re.search(r"belong to multiple patients", result.output), result.output


def test_metadata_validate_non_utf8(runner, cli_run):
    with runner.isolated_filesystem():
        Path("foo.csv").write_text("diagnosis,sex\nfoo,bar", encoding="utf-16")

        result = cli_run(["metadata", "validate", "foo.csv"])

    assert result.exit_code == 1, result.exception
    assert re.search(r"foo.csv is not UTF-8 encoded", result.output), result.output


@pytest.mark.usefixtures("_mock_image_metadata")
@pytest.mark.parametrize(
    "cli_runner",
    [lf("cli_run"), lf("cli_run_non_utf8")],
)
def test_metadata_download_stdout(cli_runner):
    result = cli_runner(["metadata", "download"])
    assert result.exit_code == 0, result.exception
    assert re.search(r"ISIC_0000000.*Foo.*CC-0.*melanoma.*male", result.output), result.output


@pytest.mark.usefixtures("_mock_image_metadata")
def test_metadata_download_stdout_failed_login_restore(cli_run, mocker, tmp_path):
    from isic_cli.oauth import IsicOAuthClient

    # a saved login exists, but restoring it (e.g. refreshing a revoked token) fails
    token_path = tmp_path / "token.json"
    token_path.write_text("{}")
    mocker.patch.object(
        IsicOAuthClient, "_token_path", new_callable=mocker.PropertyMock, return_value=token_path
    )
    mocker.patch.object(IsicOAuthClient, "maybe_restore_login", return_value=None)

    result = cli_run(["metadata", "download"])

    assert result.exit_code == 0, result.exception
    assert "Something went wrong with restoring a login" in result.stderr
    assert result.stdout.startswith("isic_id,"), result.stdout


@pytest.mark.usefixtures("_mock_image_metadata", "_isolated_filesystem")
@pytest.mark.parametrize(
    "cli_runner",
    [lf("cli_run"), lf("cli_run_non_utf8")],
)
def test_metadata_download_file(cli_runner):
    result = cli_runner(["metadata", "download", "-o", "foo.csv"])

    assert result.exit_code == 0, result.exception

    with Path("foo.csv").open() as f:
        output = f.read()

    assert re.search(r"ISIC_0000000.*Foo.*CC-0.*melanoma.*male", output), output


@pytest.mark.usefixtures("_isolated_filesystem")
def test_metadata_download_no_results(cli_run, mocker):
    mocker.patch("isic_cli.cli.metadata.get_num_images", return_value=0)
    mocker.patch("isic_cli.cli.metadata.get_images", return_value=iter([]))

    result = cli_run(["metadata", "download", "-o", "foo.csv"])

    assert result.exit_code == 0, result.exception
    assert Path("foo.csv").read_text().splitlines() == ["isic_id,attribution,copyright_license"]


@pytest.mark.usefixtures("_mock_image_metadata", "_isolated_filesystem")
@pytest.mark.parametrize(
    "output_file", ["/metadata.csv", f"{'1' * 255}.csv"], ids=["no_permissions", "bad_filename"]
)
def test_metadata_download_permission_denied(cli_run, output_file):
    if sys.platform == "win32" and output_file == "/metadata.csv":
        pytest.skip("Windows doesn't support this test")

    result = cli_run(["metadata", "download", "-o", output_file])
    # it's important that the exit code is 2 and not 1, because the key constraint of this
    # functionality is that the user gets the error message before spending their time
    # downloading the data. exit code 2 is for usage errors with click.
    assert result.exit_code == 2, result.exception
    assert re.search(r"Permission denied", result.output), result.output


@pytest.mark.skipif(sys.platform == "win32", reason="chmod doesn't restrict directory writes")
@pytest.mark.usefixtures("_mock_image_metadata", "_isolated_filesystem")
def test_metadata_download_unwritable_output(cli_run):
    readonly = Path("readonly")
    readonly.mkdir()
    readonly.chmod(0o555)
    try:
        result = cli_run(["metadata", "download", "-o", str(readonly / "child.csv")])
    finally:
        readonly.chmod(0o755)

    assert result.exit_code == 2
    assert re.search(r"Permission denied", result.output), result.output
    # probe must be side-effect-free: a failed validation leaves no stray file
    assert not (readonly / "child.csv").exists()


@pytest.mark.usefixtures("_mock_image_metadata", "_isolated_filesystem")
@pytest.mark.parametrize(
    "cli_runner",
    [lf("cli_run"), lf("cli_run_non_utf8")],
)
def test_metadata_download_newlines(cli_runner):
    result = cli_runner(["metadata", "download", "-o", "foo.csv"])

    assert result.exit_code == 0, result.exception

    with Path("foo.csv").open() as f:
        output = f.read()

    assert output.count("\n") == 3, output
