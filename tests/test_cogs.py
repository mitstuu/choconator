import asyncio
from types import SimpleNamespace

from discord.ext import commands
import pytest

from cogs.fun_cog import setup as setup_fun
from cogs.user_commands import UserCommands, setup as setup_user
from cogs.utility_cog import UtilityCog, setup as setup_utility


@pytest.mark.asyncio
async def test_fun_cog_setup():
    bot = SimpleNamespace(add_cog=lambda cog: asyncio.sleep(0))
    await setup_fun(bot)


@pytest.mark.asyncio
async def test_user_setup():
    bot = SimpleNamespace(add_cog=lambda cog: asyncio.sleep(0))
    await setup_user(bot)


@pytest.mark.asyncio
async def test_revivechat_allowed_channel():
    cog = UserCommands(SimpleNamespace())
    sent = []

    async def send(message, **kwargs):
        sent.append((message, kwargs))

    ctx = SimpleNamespace(
        channel=SimpleNamespace(id=820784545426964480),
        send=send,
    )
    await cog.revivechat.callback(cog, ctx)
    assert "Stop touching grass" in sent[0][0]


@pytest.mark.asyncio
async def test_revivechat_wrong_channel():
    cog = UserCommands(SimpleNamespace())
    sent = []

    async def send(message):
        sent.append(message)

    ctx = SimpleNamespace(channel=SimpleNamespace(id=1), send=send)
    await cog.revivechat.callback(cog, ctx)
    assert "820784545426964480" in sent[0]


@pytest.mark.asyncio
async def test_revivechat_cooldown_error():
    cog = UserCommands(SimpleNamespace())
    sent = []

    async def send(message, **kwargs):
        sent.append(message)

    ctx = SimpleNamespace(send=send)
    cooldown = commands.Cooldown(1, 1800)
    error = commands.CommandOnCooldown(cooldown, 61, commands.BucketType.guild)
    await UserCommands.revivechat_error(cog, ctx, error)
    assert "2 minutes" in sent[0]


@pytest.mark.asyncio
async def test_revivechat_other_error():
    cog = UserCommands(SimpleNamespace())
    error = RuntimeError("boom")
    with pytest.raises(RuntimeError, match="boom"):
        await UserCommands.revivechat_error(
            cog,
            SimpleNamespace(send=lambda *args, **kwargs: asyncio.sleep(0)),
            error,
        )


@pytest.mark.asyncio
async def test_utility_ping(monkeypatch):
    cog = UtilityCog.__new__(UtilityCog)
    cog.bot = SimpleNamespace(latency=0.1234)
    sent = []

    async def send_message(message):
        sent.append(message)

    interaction = SimpleNamespace(
        response=SimpleNamespace(send_message=send_message)
    )
    await cog.ping.callback(cog, interaction)
    assert "123 milliseconds" in sent[0]


@pytest.mark.asyncio
async def test_utility_birthday_valid(monkeypatch):
    cog = UtilityCog.__new__(UtilityCog)
    sent = []

    async def send(message):
        sent.append(message)

    await cog.birthday.callback(cog, SimpleNamespace(send=send), 1, 1, 2000)
    assert "01 January" in sent[0]


@pytest.mark.asyncio
async def test_utility_birthday_invalid(monkeypatch):
    cog = UtilityCog.__new__(UtilityCog)
    sent = []

    async def send(message):
        sent.append(message)

    await cog.birthday.callback(cog, SimpleNamespace(send=send), 31, 2, 2000)
    assert "valid birthday" in sent[0]


@pytest.mark.asyncio
async def test_utility_check_birthdays_and_before_loop():
    cog = UtilityCog.__new__(UtilityCog)
    cog.bot = SimpleNamespace()
    assert await cog.check_birthdays.coro(cog) is None
    assert await UtilityCog.before_check_birthdays(cog) is None


@pytest.mark.asyncio
async def test_utility_member_join(monkeypatch):
    cog = UtilityCog.__new__(UtilityCog)
    sent = []

    async def send(*args, **kwargs):
        sent.append((args, kwargs))

    welcome_card = SimpleNamespace(send=send)
    welcome_chat = SimpleNamespace(send=send)
    rules = SimpleNamespace(mention="#rules")
    welcomers = SimpleNamespace(mention="@welcomers")
    member = SimpleNamespace(
        bot=False,
        joined_at=None,
        display_name="Tester",
        avatar=SimpleNamespace(url="https://example.com/avatar.png"),
        mention="@Tester",
        guild=SimpleNamespace(
            text_channels=[welcome_card, welcome_chat],
            roles=[welcomers],
        ),
    )
    monkeypatch.setattr(
        "cogs.utility_cog.discord.utils.get",
        lambda items, id=None: (
            welcome_card if id == 775210285853835265
            else rules if id == 775210186364813372
            else welcome_chat if id == 820784545426964480
            else welcomers
        ),
    )
    await cog.on_member_join(member)
    assert sent


@pytest.mark.asyncio
async def test_utility_member_join_ignored(monkeypatch):
    cog = UtilityCog.__new__(UtilityCog)
    member = SimpleNamespace(bot=True, joined_at=None)
    await cog.on_member_join(member)

    member = SimpleNamespace(bot=False, joined_at=object())
    await cog.on_member_join(member)


@pytest.mark.asyncio
async def test_utility_member_join_missing_welcome_channel(monkeypatch):
    cog = UtilityCog.__new__(UtilityCog)
    member = SimpleNamespace(
        bot=False,
        joined_at=None,
        display_name="Tester",
        avatar=SimpleNamespace(url="https://example.com/avatar.png"),
        mention="@Tester",
        guild=SimpleNamespace(text_channels=[], roles=[]),
    )
    monkeypatch.setattr(
        "cogs.utility_cog.discord.utils.get",
        lambda items, id=None: (
            SimpleNamespace(mention="#rules")
            if id == 775210186364813372
            else SimpleNamespace(send=lambda *args, **kwargs: asyncio.sleep(0))
            if id == 820784545426964480
            else None
        ),
    )
    await cog.on_member_join(member)


@pytest.mark.asyncio
async def test_utility_member_join_missing_welcomers_role(monkeypatch):
    cog = UtilityCog.__new__(UtilityCog)
    sent = []

    async def send(*args, **kwargs):
        sent.append((args, kwargs))

    welcome_card = SimpleNamespace(send=send)
    welcome_chat = SimpleNamespace(send=send)
    member = SimpleNamespace(
        bot=False,
        joined_at=None,
        display_name="Tester",
        avatar=SimpleNamespace(url="https://example.com/avatar.png"),
        mention="@Tester",
        guild=SimpleNamespace(
            text_channels=[welcome_card, welcome_chat],
            roles=[],
        ),
    )
    monkeypatch.setattr(
        "cogs.utility_cog.discord.utils.get",
        lambda items, id=None: (
            welcome_card if id == 775210285853835265
            else SimpleNamespace(mention="#rules") if id == 775210186364813372
            else welcome_chat if id == 820784545426964480
            else None
        ),
    )
    await cog.on_member_join(member)
    assert len(sent) == 1


@pytest.mark.asyncio
async def test_utility_setup(monkeypatch):
    monkeypatch.setattr(
        UtilityCog.check_birthdays,
        "start",
        lambda: None,
        raising=False,
    )
    bot = SimpleNamespace(
        add_cog=lambda cog: asyncio.sleep(0),
        tree=SimpleNamespace(sync=lambda guild=None: asyncio.sleep(0)),
    )
    await setup_utility(bot)
