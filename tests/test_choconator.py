import asyncio
import importlib
import runpy
import sys
from types import SimpleNamespace

import pytest


@pytest.fixture
def bot_module(monkeypatch):
    monkeypatch.setenv("CHOCONATOR_TOKEN", "test-token")
    sys.modules.pop("choconator", None)
    return importlib.import_module("choconator")


@pytest.mark.asyncio
async def test_load_cogs_success_without_setup(bot_module, monkeypatch):
    async def fail_setup(bot):
        raise AssertionError("setup should not be called")

    fake_module = SimpleNamespace()
    fake_module.setup = fail_setup
    monkeypatch.setattr(bot_module.importlib, "import_module", lambda name: fake_module)
    monkeypatch.setattr(
        bot_module,
        "cog_directory",
        bot_module.Path("/tmp") / "cogs",
    )

    fake_directory = SimpleNamespace(
        glob=lambda pattern: [
            bot_module.Path("/tmp/cogs/loaded.py"),
            bot_module.Path("/tmp/cogs/__init__.py"),
        ]
    )
    monkeypatch.setattr(bot_module, "cog_directory", fake_directory)
    await bot_module.load_cogs()


@pytest.mark.asyncio
async def test_load_cogs_import_failure(bot_module, monkeypatch):
    def fail_import(name):
        raise RuntimeError("import failed")

    monkeypatch.setattr(bot_module.importlib, "import_module", fail_import)
    monkeypatch.setattr(
        bot_module,
        "cog_directory",
        SimpleNamespace(
            glob=lambda pattern: [bot_module.Path("/tmp/cogs/broken.py")]
        ),
    )

    await bot_module.load_cogs()


@pytest.mark.asyncio
async def test_load_cogs_setup_called(bot_module, monkeypatch):
    called = []

    async def setup(bot):
        called.append(bot)

    monkeypatch.setattr(
        bot_module.importlib,
        "import_module",
        lambda name: SimpleNamespace(setup=setup),
    )
    monkeypatch.setattr(
        bot_module,
        "cog_directory",
        SimpleNamespace(
            glob=lambda pattern: [bot_module.Path("/tmp/cogs/loaded.py")]
        ),
    )

    await bot_module.load_cogs()
    assert called == [bot_module.bot]


@pytest.mark.asyncio
async def test_on_ready_with_bot_user(bot_module, monkeypatch):
    async def sync(*, guild=None):
        if guild is None:
            return [SimpleNamespace(name="global")]
        return [SimpleNamespace(name="guild")]

    bot_module.bot = SimpleNamespace(
        user=SimpleNamespace(id=123),
        guilds=[SimpleNamespace(name="Guild")],
        application_id=456,
        tree=SimpleNamespace(sync=sync),
        change_presence=lambda activity: asyncio.sleep(0),
    )
    await bot_module.on_ready()


@pytest.mark.asyncio
async def test_on_ready_without_bot_user(bot_module, monkeypatch):
    async def sync(*, guild=None):
        return []

    bot_module.bot = SimpleNamespace(
        user=None,
        guilds=[],
        application_id=456,
        tree=SimpleNamespace(sync=sync),
        change_presence=lambda activity: asyncio.sleep(0),
    )
    await bot_module.on_ready()


@pytest.mark.asyncio
async def test_on_disconnect(bot_module, capsys):
    await bot_module.on_disconnect()
    assert "disconnected" in capsys.readouterr().out


@pytest.mark.asyncio
async def test_main(bot_module, monkeypatch):
    called = []

    async def load_cogs():
        called.append("load")

    async def start(token):
        called.append(token)

    monkeypatch.setattr(bot_module, "load_cogs", load_cogs)
    monkeypatch.setattr(bot_module.bot, "start", start)
    await bot_module.main()
    assert called == ["load", "test-token"]


def test_missing_token(monkeypatch):
    monkeypatch.delenv("CHOCONATOR_TOKEN", raising=False)
    sys.modules.pop("choconator", None)
    with pytest.raises(SystemExit, match="1"):
        importlib.import_module("choconator")


def test_main_module_entrypoint(monkeypatch):
    monkeypatch.setenv("CHOCONATOR_TOKEN", "test-token")
    monkeypatch.setattr(asyncio, "run", lambda coroutine: coroutine.close())
    runpy.run_module("choconator", run_name="__main__")
