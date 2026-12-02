"""CLI stories: every invocation a single beat."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import lib_cli_exit_tools
import pytest
import rich_click as click

from keep_github_workflows_active import __init__conf__
from keep_github_workflows_active import cli as cli_mod
from keep_github_workflows_active.typed_click import option

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Sequence

    from click.testing import CliRunner, Result


@dataclass(slots=True)
class CapturedRun:
    """Record of a single ``lib_cli_exit_tools.run_cli`` invocation.

    Attributes
    ----------
    command:
        Command object passed to ``run_cli``.
    argv:
        Argument vector forwarded to the command, when any.
    prog_name:
        Program name announced in the help output.
    signal_specs:
        Signal handlers registered by the runner.
    install_signals:
        ``True`` when the runner installed default signal handlers.
    """

    command: Any
    argv: Sequence[str] | None
    prog_name: str | None
    signal_specs: Any
    install_signals: bool


def _capture_run_cli(target: list[CapturedRun]) -> Callable[..., int]:
    """Return a stub that records ``lib_cli_exit_tools.run_cli`` invocations.

    Why
        Tests assert that the CLI delegates to ``lib_cli_exit_tools`` with the
        expected arguments; recording each call keeps those assertions readable.

    Inputs
        target:
            Mutable list that will collect :class:`CapturedRun` entries.

    Outputs
        Callable[..., int]:
            Replacement for ``lib_cli_exit_tools.run_cli``.
    """

    def _run(
        command: Any,
        argv: Sequence[str] | None = None,
        *,
        prog_name: str | None = None,
        signal_specs: Any = None,
        install_signals: bool = True,
    ) -> int:
        target.append(
            CapturedRun(
                command=command,
                argv=argv,
                prog_name=prog_name,
                signal_specs=signal_specs,
                install_signals=install_signals,
            )
        )
        return 42

    return _run


@pytest.mark.os_agnostic
def test_when_we_snapshot_traceback_the_initial_state_is_quiet(isolated_traceback_config: None) -> None:
    assert cli_mod.snapshot_traceback_state() == (False, False)


@pytest.mark.os_agnostic
def test_when_we_enable_traceback_the_config_sings_true(isolated_traceback_config: None) -> None:
    cli_mod.apply_traceback_preferences(enabled=True)

    assert lib_cli_exit_tools.config.traceback is True
    assert lib_cli_exit_tools.config.traceback_force_color is True


@pytest.mark.os_agnostic
def test_when_we_restore_traceback_the_config_whispers_false(isolated_traceback_config: None) -> None:
    previous = cli_mod.snapshot_traceback_state()
    cli_mod.apply_traceback_preferences(enabled=True)

    cli_mod.restore_traceback_state(previous)

    assert lib_cli_exit_tools.config.traceback is False
    assert lib_cli_exit_tools.config.traceback_force_color is False


@pytest.mark.os_agnostic
def test_when_info_runs_with_traceback_the_choice_is_shared(
    monkeypatch: pytest.MonkeyPatch,
    isolated_traceback_config: None,
    preserve_traceback_state: None,
) -> None:
    notes: list[tuple[bool, bool]] = []

    def record() -> None:
        notes.append(
            (
                lib_cli_exit_tools.config.traceback,
                lib_cli_exit_tools.config.traceback_force_color,
            )
        )

    monkeypatch.setattr(cli_mod.__init__conf__, "print_info", record)

    exit_code = cli_mod.main(["--traceback", "info"])

    assert exit_code == 0
    assert notes == [(True, True)]
    assert lib_cli_exit_tools.config.traceback is False
    assert lib_cli_exit_tools.config.traceback_force_color is False


@pytest.mark.os_agnostic
def test_when_main_is_called_it_delegates_to_run_cli(monkeypatch: pytest.MonkeyPatch) -> None:
    ledger: list[CapturedRun] = []
    monkeypatch.setattr(lib_cli_exit_tools, "run_cli", _capture_run_cli(ledger))

    result = cli_mod.main(["info"])

    assert result == 42
    assert ledger == [
        CapturedRun(
            command=cli_mod.cli,
            argv=["info"],
            prog_name=__init__conf__.shell_command,
            signal_specs=None,
            install_signals=True,
        )
    ]


@pytest.mark.os_agnostic
def test_when_cli_runs_without_arguments_help_is_printed(
    cli_runner: CliRunner,
) -> None:
    result = cli_runner.invoke(cli_mod.cli, [])

    assert result.exit_code == 0
    assert "Usage:" in result.output


@pytest.mark.os_agnostic
def test_when_main_receives_no_arguments_help_is_printed(
    monkeypatch: pytest.MonkeyPatch,
    cli_runner: CliRunner,
    isolated_traceback_config: None,
) -> None:
    outputs: list[str] = []

    def fake_run_cli(
        command: Any,
        argv: Sequence[str] | None = None,
        *,
        prog_name: str | None = None,
        signal_specs: Any = None,
        install_signals: bool = True,
    ) -> int:
        args = [] if argv is None else list(argv)
        result: Result = cli_runner.invoke(command, args)
        if result.exception is not None:
            raise result.exception
        outputs.append(result.output)
        return result.exit_code

    monkeypatch.setattr(lib_cli_exit_tools, "run_cli", fake_run_cli)

    exit_code = cli_mod.main([])

    assert exit_code == 0
    assert outputs and "Usage:" in outputs[0]


@pytest.mark.os_agnostic
@pytest.mark.parametrize("flag", ["--traceback", "--no-traceback"])
def test_when_only_a_traceback_flag_is_given_help_is_printed(
    flag: str,
    isolated_traceback_config: None,
    preserve_traceback_state: None,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = cli_mod.main([flag])

    assert exit_code == 0
    assert "Usage:" in capsys.readouterr().out


_VALUE_COMMAND = "fail-with-label"


@pytest.fixture
def value_option_command() -> Iterator[str]:
    """Register a test-only command that takes a value option and always fails, then remove it."""

    @click.command(_VALUE_COMMAND)
    @option("--label", default="")
    def fail_with_label(label: str) -> None:
        raise RuntimeError(f"failed for label {label!r}")

    cli_mod.cli.add_command(fail_with_label)
    try:
        yield _VALUE_COMMAND
    finally:
        cli_mod.cli.commands.pop(_VALUE_COMMAND, None)


@pytest.mark.os_agnostic
@pytest.mark.parametrize(
    ("flags", "shows_traceback"),
    [(("--no-traceback", "--traceback"), True), (("--traceback", "--no-traceback"), False)],
)
def test_the_last_traceback_flag_decides_as_click_parses_it(
    *,
    flags: tuple[str, ...],
    shows_traceback: bool,
    isolated_traceback_config: None,
    preserve_traceback_state: None,
    capsys: pytest.CaptureFixture[str],
    strip_ansi: Callable[[str], str],
) -> None:
    exit_code = cli_mod.main([*flags, "fail"])

    plain_err = strip_ansi(capsys.readouterr().err)

    assert exit_code != 0
    assert "RuntimeError: I should fail" in plain_err
    assert ("Traceback (most recent call last)" in plain_err) is shows_traceback


@pytest.mark.os_agnostic
def test_a_no_traceback_token_taken_as_an_option_value_leaves_the_traceback_on(
    value_option_command: str,
    isolated_traceback_config: None,
    preserve_traceback_state: None,
    capsys: pytest.CaptureFixture[str],
    strip_ansi: Callable[[str], str],
) -> None:
    exit_code = cli_mod.main(["--traceback", value_option_command, "--label", "--no-traceback"])

    plain_err = strip_ansi(capsys.readouterr().err)

    assert exit_code != 0
    assert "failed for label '--no-traceback'" in plain_err
    assert "Traceback (most recent call last)" in plain_err


@pytest.mark.os_agnostic
def test_when_traceback_flag_is_passed_the_full_story_is_printed(
    isolated_traceback_config: None,
    capsys: pytest.CaptureFixture[str],
    strip_ansi: Callable[[str], str],
) -> None:
    exit_code = cli_mod.main(["--traceback", "fail"])

    plain_err = strip_ansi(capsys.readouterr().err)

    assert exit_code != 0
    assert "Traceback (most recent call last)" in plain_err
    assert "RuntimeError: I should fail" in plain_err
    assert "[TRUNCATED" not in plain_err
    assert lib_cli_exit_tools.config.traceback is False
    assert lib_cli_exit_tools.config.traceback_force_color is False


@pytest.mark.os_agnostic
def test_when_hello_is_invoked_the_cli_smiles(cli_runner: CliRunner) -> None:
    result: Result = cli_runner.invoke(cli_mod.cli, ["hello"])

    assert result.exit_code == 0
    assert result.output == "Hello World\n"


@pytest.mark.os_agnostic
def test_when_fail_is_invoked_the_cli_raises(cli_runner: CliRunner) -> None:
    result: Result = cli_runner.invoke(cli_mod.cli, ["fail"])

    assert result.exit_code != 0
    assert isinstance(result.exception, RuntimeError)


@pytest.mark.os_agnostic
def test_enable_all_workflows_command_uses_fallbacks(
    monkeypatch: pytest.MonkeyPatch,
    cli_runner: CliRunner,
) -> None:
    calls: list[tuple[str, str]] = []

    def fake_owner() -> str:
        return "fallback-owner"

    def fake_token() -> str:
        return "fallback-token"

    def capture_enable_all_workflows(*, owner: str, github_token: str) -> None:
        calls.append((owner, github_token))

    monkeypatch.setattr(cli_mod.keep_active, "get_owner", fake_owner)
    monkeypatch.setattr(cli_mod.keep_active, "get_github_token", fake_token)
    monkeypatch.setattr(cli_mod.keep_active, "enable_all_workflows", capture_enable_all_workflows)

    result = cli_runner.invoke(cli_mod.cli, ["enable-all-workflows"])

    assert result.exit_code == 0
    assert calls == [("fallback-owner", "fallback-token")]


@pytest.mark.os_agnostic
def test_delete_old_workflow_runs_command_accepts_overrides(
    monkeypatch: pytest.MonkeyPatch,
    cli_runner: CliRunner,
) -> None:
    recorded: list[tuple[str, str, int]] = []

    def pass_owner(value: str | None) -> str:
        return value or "unused"

    def pass_token(value: str | None) -> str:
        return value or "unused"

    def capture_delete_old_workflow_runs(
        *,
        owner: str,
        github_token: str,
        number_of_workflow_runs_to_keep: int,
    ) -> None:
        recorded.append((owner, github_token, number_of_workflow_runs_to_keep))

    monkeypatch.setattr(cli_mod, "_fallback_owner", pass_owner)
    monkeypatch.setattr(cli_mod, "_fallback_token", pass_token)
    monkeypatch.setattr(cli_mod.keep_active, "delete_old_workflow_runs", capture_delete_old_workflow_runs)

    result = cli_runner.invoke(
        cli_mod.cli,
        ["delete-old-workflow-runs", "--owner", "demo", "--token", "tok", "--keep", "7"],
    )

    assert result.exit_code == 0
    assert recorded == [("demo", "tok", 7)]


@pytest.mark.os_agnostic
def test_when_info_is_invoked_the_metadata_is_displayed(cli_runner: CliRunner) -> None:
    result: Result = cli_runner.invoke(cli_mod.cli, ["info"])

    assert result.exit_code == 0
    assert f"Info for {__init__conf__.name}:" in result.output
    assert __init__conf__.version in result.output


@pytest.mark.os_agnostic
def test_when_an_unknown_command_is_used_a_helpful_error_appears(cli_runner: CliRunner) -> None:
    result: Result = cli_runner.invoke(cli_mod.cli, ["does-not-exist"])

    assert result.exit_code != 0
    assert "No such command" in result.output


@pytest.mark.os_agnostic
def test_when_restore_is_disabled_the_traceback_choice_remains(
    isolated_traceback_config: None,
    preserve_traceback_state: None,
) -> None:
    cli_mod.apply_traceback_preferences(enabled=False)

    cli_mod.main(["--traceback", "hello"], restore_traceback=False)

    assert lib_cli_exit_tools.config.traceback is True
    assert lib_cli_exit_tools.config.traceback_force_color is True
