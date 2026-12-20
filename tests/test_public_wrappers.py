from __future__ import annotations

from io import StringIO

import glowpy as glow


def test_top_level_wrappers_use_context_console() -> None:
    stdout = StringIO()
    stderr = StringIO()

    with glow.config(stdout=stdout, stderr=stderr, profile=glow.plain_profile()):
        glow.print("hello", style="muted")
        glow.info("info")
        glow.success("saved")
        glow.warning("warn")
        glow.error("bad")
        assert glow.text("x").render() == "x"
        assert glow.badge("B").render() == "[B]"
        assert "panel" in glow.panel("panel").render()
        assert glow.group(["a", "b"]).render() == "a\nb"
        assert "title" in glow.page("body", title="title").render()
        assert "name" in glow.table([{"name": "api"}]).render()
        assert "OK" in glow.status_table([{"name": "api", "status": "ok"}]).render()
        assert list(glow.progress([1], label="P")) == [1]
        with glow.spinner("S"):
            pass
        assert glow.input("Name", default="Ada").default == "Ada"
        assert glow.confirm("Go").default is False
        assert "root" in glow.tree("root").render()
        assert "Build" in glow.checklist("Deploy", [("Build", "done")]).render()
        assert "service" in glow.kv({"service": "api"}).render()
        assert "Result" in glow.result("ok").render()
        assert "Command succeeded" in glow.command_result("true", exit_code=0).render()
        assert "Timeline" in glow.timeline("Timeline", [("done", "done")]).render()

    assert "hello" in stdout.getvalue()
    assert "SUCCESS: saved" in stdout.getvalue()
    assert "WARNING: warn" in stderr.getvalue()
    assert "ERROR: bad" in stderr.getvalue()


def test_log_helper_uses_context_console() -> None:
    stdout = StringIO()
    stderr = StringIO()

    with glow.config(stdout=stdout, stderr=stderr, profile=glow.plain_profile()):
        glow.log.info("starting")
        glow.log.warning("careful")
        glow.log.error("failed", exc=RuntimeError("timeout"))

    assert "INFO: starting" in stdout.getvalue()
    assert "WARNING: careful" in stderr.getvalue()
    assert "Detail: timeout" in stderr.getvalue()
