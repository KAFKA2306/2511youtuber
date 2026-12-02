from types import SimpleNamespace

from apps.youtube import cli


def test_run_completes_without_discord_summary(monkeypatch, tmp_path):
    config = SimpleNamespace(
        workflow=SimpleNamespace(default_run_dir=str(tmp_path)),
        steps=SimpleNamespace(
            youtube=SimpleNamespace(enabled=False, dry_run=True, default_visibility="private")
        ),
    )
    result = SimpleNamespace(
        status="success",
        duration_seconds=1.0,
        outputs={"collect_news": str(tmp_path / "news.json")},
        errors=[],
    )

    class Orchestrator:
        def __init__(self, **kwargs):
            self.state = SimpleNamespace(outputs={"collect_news": str(tmp_path / "news.json")})

        def execute(self):
            return result

    monkeypatch.setattr(cli.Config, "load", lambda: config)
    monkeypatch.setattr(cli, "_build_steps", lambda *args: [])
    monkeypatch.setattr(cli, "WorkflowOrchestrator", Orchestrator)

    assert cli.run() == 0
