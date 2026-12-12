from typer.testing import CliRunner

from andycraft import __version__
from andycraft.cli import app

runner = CliRunner()


def test_cli_exposes_version_command() -> None:
    result = runner.invoke(app, ["version"])

    assert result.exit_code == 0
    assert result.stdout.strip() == f"AndyCraft {__version__}"
