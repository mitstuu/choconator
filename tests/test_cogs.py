import asyncio
from datetime import timedelta
from types import SimpleNamespace

import discord
import pytest
from discord.ext import commands

from cogs import admin_cog, moderation_cog
from cogs.admin_cog import AdminCog, setup as setup_admin
from cogs.command_utils import complete_action, require_permissions
from cogs.fun_cog import FunCog, setup as setup_fun
from cogs.moderation_cog import ModerationCog, setup as setup_moderation
from cogs.user_commands import UserCommands, setup as setup_user
from cogs.utility_cog import UtilityCog, setup as setup_utility


class FakeResponse:
    def __init__(self):
        self.messages = []
        self.deferred = None

    async def send_message(self, content=None, **kwargs):
        self.messages.append((content, kwargs))

    async def defer(self, **kwargs):
        self.deferred = kwargs

    async def send(self, content=None, **kwargs):
        self.messages.append((content, kwargs))


def interaction(
    *,
    user_permissions=None,
    bot_permissions=None,
    channel=None,
):
    return SimpleNamespace(
        permissions=user_permissions or discord.Permissions.none(),
        app_permissions=bot_permissions or discord.Permissions.none(),
        response=FakeResponse(),
        followup=FakeResponse(),
        channel=channel,
    )


class FakeTextChannel:
    def __init__(self, *, purge_result=None):
        self.sent = []
        self.purge_result = purge_result or []

    async def send(self, message, **kwargs):
        self.sent.append((message, kwargs))

    async def purge(self, *, limit):
        self.purge_limit = limit
        return self.purge_result


@pytest.mark.asyncio
async def test_permission_helper_denies_user():
    call = interaction()
    assert not await require_permissions(call, "ban_members", ("ban_members",))
    assert call.response.messages[0][1]["ephemeral"] is True
    assert "ban_members" in call.response.messages[0][0]


@pytest.mark.asyncio
async def test_permission_helper_denies_bot():
    call = interaction(
        user_permissions=discord.Permissions(kick_members=True),
    )
    assert not await require_permissions(call, "kick_members", ("kick_members",))
    assert call.response.messages[0][1]["ephemeral"] is True
    assert "I need" in call.response.messages[0][0]


@pytest.mark.asyncio
async def test_permission_helper_allows_action_and_empty_bot_permissions():
    call = interaction(user_permissions=discord.Permissions(manage_messages=True))
    assert await require_permissions(call, "manage_messages")
    assert call.response.messages == []


@pytest.mark.asyncio
async def test_complete_action_success():
    call = interaction()
    await complete_action(call, asyncio.sleep(0), "Done.")
    assert call.response.messages == [("Done.", {"ephemeral": True})]


@pytest.mark.asyncio
async def test_complete_action_http_error():
    call = interaction()
    response = SimpleNamespace(status=500, reason="Server Error")
    error = discord.HTTPException(response, "failed")

    async def fail():
        raise error

    await complete_action(call, fail(), "Should not be sent.")
    assert call.response.messages[0][1]["ephemeral"] is True
    assert "could not complete" in call.response.messages[0][0]


@pytest.mark.asyncio
async def test_admin_setup():
    added = []

    async def add_cog(cog):
        added.append(cog)

    await setup_admin(SimpleNamespace(add_cog=add_cog))
    assert isinstance(added[0], AdminCog)


@pytest.mark.asyncio
async def test_announce_denies_user_without_manage_messages():
    cog = AdminCog(SimpleNamespace())
    call = interaction()
    await cog.announce.callback(cog, call, "Hello")
    assert call.response.messages[0][1]["ephemeral"] is True


@pytest.mark.asyncio
async def test_announce_denies_bot_without_send_permission():
    cog = AdminCog(SimpleNamespace())
    call = interaction(
        user_permissions=discord.Permissions(manage_messages=True),
        channel=FakeTextChannel(),
    )
    await cog.announce.callback(cog, call, "Hello")
    assert call.response.messages[0][1]["ephemeral"] is True
    assert "send_messages" in call.response.messages[0][0]


@pytest.mark.asyncio
async def test_announce_rejects_non_text_channel():
    cog = AdminCog(SimpleNamespace())
    call = interaction(
        user_permissions=discord.Permissions(manage_messages=True),
        bot_permissions=discord.Permissions(send_messages=True),
        channel=object(),
    )
    await cog.announce.callback(cog, call, "Hello")
    assert "text channels" in call.response.messages[0][0]


@pytest.mark.asyncio
async def test_announce_suppresses_mentions(monkeypatch):
    monkeypatch.setattr(admin_cog.discord, "TextChannel", FakeTextChannel)
    channel = FakeTextChannel()
    cog = AdminCog(SimpleNamespace())
    call = interaction(
        user_permissions=discord.Permissions(manage_messages=True),
        bot_permissions=discord.Permissions(send_messages=True),
        channel=channel,
    )
    await cog.announce.callback(cog, call, "@everyone hello")
    assert channel.sent[0][0] == "@everyone hello"
    assert channel.sent[0][1]["allowed_mentions"].everyone is False
    assert call.response.messages[0][1]["ephemeral"] is True


@pytest.mark.asyncio
async def test_moderation_setup():
    added = []

    async def add_cog(cog):
        added.append(cog)

    await setup_moderation(SimpleNamespace(add_cog=add_cog))
    assert isinstance(added[0], ModerationCog)


@pytest.mark.asyncio
async def test_all_cogs_register_unique_application_commands():
    bot = commands.Bot(
        command_prefix="c.",
        intents=discord.Intents.none(),
        help_command=None,
    )
    for setup in (
        setup_admin,
        setup_moderation,
        setup_fun,
        setup_user,
        setup_utility,
    ):
        await setup(bot)

    registered_commands = bot.tree.get_commands()
    registered_commands.extend(
        bot.tree.get_commands(guild=discord.Object(id=775209879921098792))
    )
    commands_by_name = {command.name: command for command in registered_commands}
    assert {
        "help",
        "ping",
        "birthday",
        "revivechat",
        "announce",
        "kick",
        "ban",
        "timeout",
        "purge",
        "coinflip",
        "roll",
        "eightball",
    }.issubset(commands_by_name), sorted(commands_by_name)
    assert commands_by_name["ban"].default_permissions.ban_members
    assert bot.get_command("help") is None
    await bot.close()


@pytest.mark.asyncio
async def test_kick_denies_user_and_bot_permissions():
    cog = ModerationCog(SimpleNamespace())
    denied_user = interaction()
    member = SimpleNamespace(mention="@member", kick=lambda **kwargs: asyncio.sleep(0))
    await cog.kick.callback(cog, denied_user, member)
    assert "kick_members" in denied_user.response.messages[0][0]

    denied_bot = interaction(user_permissions=discord.Permissions(kick_members=True))
    await cog.kick.callback(cog, denied_bot, member)
    assert denied_bot.response.messages[0][1]["ephemeral"] is True


@pytest.mark.asyncio
async def test_kick_member():
    cog = ModerationCog(SimpleNamespace())
    calls = []

    async def kick(**kwargs):
        calls.append(kwargs)

    member = SimpleNamespace(mention="@member", kick=kick)
    call = interaction(
        user_permissions=discord.Permissions(kick_members=True),
        bot_permissions=discord.Permissions(kick_members=True),
    )
    await cog.kick.callback(cog, call, member, "rule violation")
    assert calls == [{"reason": "rule violation"}]
    assert "Kicked @member" in call.response.messages[0][0]


@pytest.mark.asyncio
async def test_ban_member_reports_discord_failure():
    cog = ModerationCog(SimpleNamespace())
    response = SimpleNamespace(status=403, reason="Forbidden")
    error = discord.HTTPException(response, "hierarchy")

    async def ban(**kwargs):
        raise error

    member = SimpleNamespace(mention="@member", ban=ban)
    call = interaction(
        user_permissions=discord.Permissions(ban_members=True),
        bot_permissions=discord.Permissions(ban_members=True),
    )
    await cog.ban.callback(cog, call, member)
    assert "could not complete" in call.response.messages[0][0]


@pytest.mark.asyncio
async def test_ban_denies_user_without_permission():
    cog = ModerationCog(SimpleNamespace())
    call = interaction()
    member = SimpleNamespace(mention="@member", ban=lambda **kwargs: asyncio.sleep(0))
    await cog.ban.callback(cog, call, member)
    assert "ban_members" in call.response.messages[0][0]


@pytest.mark.asyncio
async def test_timeout_member():
    cog = ModerationCog(SimpleNamespace())
    calls = []

    async def timeout(duration, *, reason=None):
        calls.append((duration, reason))

    member = SimpleNamespace(mention="@member", timeout=timeout)
    call = interaction(
        user_permissions=discord.Permissions(moderate_members=True),
        bot_permissions=discord.Permissions(moderate_members=True),
    )
    await cog.timeout.callback(cog, call, member, 15, "cool down")
    assert calls == [(timedelta(minutes=15), "cool down")]
    assert "15 minute(s)" in call.response.messages[0][0]


@pytest.mark.asyncio
async def test_timeout_denies_user_without_permission():
    cog = ModerationCog(SimpleNamespace())
    call = interaction()
    member = SimpleNamespace(
        mention="@member",
        timeout=lambda *args, **kwargs: asyncio.sleep(0),
    )
    await cog.timeout.callback(cog, call, member, 15)
    assert "moderate_members" in call.response.messages[0][0]


@pytest.mark.asyncio
async def test_purge_denies_missing_bot_permissions():
    cog = ModerationCog(SimpleNamespace())
    call = interaction(
        user_permissions=discord.Permissions(manage_messages=True),
        bot_permissions=discord.Permissions(manage_messages=True),
    )
    await cog.purge.callback(cog, call, 5)
    assert "read_message_history" in call.response.messages[0][0]


@pytest.mark.asyncio
async def test_purge_rejects_non_text_channel():
    cog = ModerationCog(SimpleNamespace())
    call = interaction(
        user_permissions=discord.Permissions(manage_messages=True),
        bot_permissions=discord.Permissions(
            manage_messages=True,
            read_message_history=True,
        ),
        channel=object(),
    )
    await cog.purge.callback(cog, call, 5)
    assert "text channels or threads" in call.response.messages[0][0]


@pytest.mark.asyncio
async def test_purge_success(monkeypatch):
    monkeypatch.setattr(moderation_cog.discord, "TextChannel", FakeTextChannel)
    channel = FakeTextChannel(purge_result=[object(), object()])
    cog = ModerationCog(SimpleNamespace())
    call = interaction(
        user_permissions=discord.Permissions(manage_messages=True),
        bot_permissions=discord.Permissions(
            manage_messages=True,
            read_message_history=True,
        ),
        channel=channel,
    )
    await cog.purge.callback(cog, call, 10)
    assert channel.purge_limit == 10
    assert call.response.deferred == {"ephemeral": True}
    assert "Deleted 2" in call.followup.messages[0][0]


@pytest.mark.asyncio
async def test_purge_reports_discord_failure(monkeypatch):
    monkeypatch.setattr(moderation_cog.discord, "TextChannel", FakeTextChannel)
    channel = FakeTextChannel()
    response = SimpleNamespace(status=403, reason="Forbidden")

    async def fail_purge(*, limit):
        raise discord.HTTPException(response, "missing permission")

    channel.purge = fail_purge
    cog = ModerationCog(SimpleNamespace())
    call = interaction(
        user_permissions=discord.Permissions(manage_messages=True),
        bot_permissions=discord.Permissions(
            manage_messages=True,
            read_message_history=True,
        ),
        channel=channel,
    )
    await cog.purge.callback(cog, call, 10)
    assert "could not delete" in call.followup.messages[0][0]


@pytest.mark.asyncio
async def test_fun_setup():
    added = []

    async def add_cog(cog):
        added.append(cog)

    await setup_fun(SimpleNamespace(add_cog=add_cog))
    assert isinstance(added[0], FunCog)


@pytest.mark.asyncio
async def test_coinflip(monkeypatch):
    monkeypatch.setattr("cogs.fun_cog.random.choice", lambda choices: "Heads")
    call = interaction()
    await FunCog(SimpleNamespace()).coinflip.callback(FunCog(None), call)
    assert "Heads" in call.response.messages[0][0]


@pytest.mark.asyncio
async def test_roll(monkeypatch):
    monkeypatch.setattr("cogs.fun_cog.random.randint", lambda low, high: high)
    cog = FunCog(SimpleNamespace())
    call = interaction()
    await cog.roll.callback(cog, call, 20)
    assert "20" in call.response.messages[0][0]


@pytest.mark.asyncio
async def test_eightball(monkeypatch):
    monkeypatch.setattr(
        "cogs.fun_cog.random.choice",
        lambda choices: choices[0],
    )
    cog = FunCog(SimpleNamespace())
    call = interaction()
    await cog.eightball.callback(cog, call, "Will this pass?")
    assert "It is certain" in call.response.messages[0][0]


@pytest.mark.asyncio
async def test_user_setup():
    added = []

    async def add_cog(cog):
        added.append(cog)

    await setup_user(SimpleNamespace(add_cog=add_cog))
    assert isinstance(added[0], UserCommands)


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
async def test_utility_setup():
    added = []

    async def add_cog(cog):
        added.append(cog)

    await setup_utility(SimpleNamespace(add_cog=add_cog))
    assert isinstance(added[0], UtilityCog)


@pytest.mark.asyncio
async def test_utility_help_hides_unavailable_commands():
    cog = UtilityCog(SimpleNamespace())
    call = interaction()
    await cog.help.callback(cog, call)
    kwargs = call.response.messages[0][1]
    assert kwargs["ephemeral"] is True
    fields = kwargs["embed"].fields
    assert [field.name for field in fields] == ["Community", "Fun"]
    assert all("/kick" not in field.value for field in fields)


@pytest.mark.asyncio
async def test_utility_help_shows_only_permitted_commands():
    cog = UtilityCog(SimpleNamespace())
    call = interaction(
        user_permissions=discord.Permissions(
            manage_messages=True,
            kick_members=True,
        ),
    )
    await cog.help.callback(cog, call)
    fields = call.response.messages[0][1]["embed"].fields
    assert [field.name for field in fields] == [
        "Community",
        "Fun",
        "Administration (Manage Messages)",
        "Moderation",
    ]
    moderation = fields[-1].value
    assert "/kick" in moderation
    assert "/purge" in moderation
    assert "/ban" not in moderation
    assert "/timeout" not in moderation


@pytest.mark.asyncio
async def test_utility_ping():
    cog = UtilityCog.__new__(UtilityCog)
    cog.bot = SimpleNamespace(latency=0.1234)
    call = interaction()
    await cog.ping.callback(cog, call)
    assert "123 milliseconds" in call.response.messages[0][0]


@pytest.mark.asyncio
async def test_utility_birthday_valid():
    cog = UtilityCog.__new__(UtilityCog)
    sent = []

    async def send(message):
        sent.append(message)

    await cog.birthday.callback(cog, SimpleNamespace(send=send), 1, 1, 2000)
    assert "01 January" in sent[0]


@pytest.mark.asyncio
async def test_utility_birthday_invalid():
    cog = UtilityCog.__new__(UtilityCog)
    sent = []

    async def send(message):
        sent.append(message)

    await cog.birthday.callback(cog, SimpleNamespace(send=send), 31, 2, 2000)
    assert "valid birthday" in sent[0]


@pytest.mark.asyncio
async def test_utility_member_join_welcomes_new_member(monkeypatch):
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
        display_name="Tester",
        display_avatar=SimpleNamespace(url="https://example.com/avatar.png"),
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
    assert len(sent) == 2
    assert "embed" in sent[0][1]


@pytest.mark.asyncio
async def test_utility_member_join_ignores_bots():
    cog = UtilityCog.__new__(UtilityCog)
    await cog.on_member_join(SimpleNamespace(bot=True))


@pytest.mark.asyncio
async def test_utility_member_join_handles_missing_welcome_channel(monkeypatch):
    cog = UtilityCog.__new__(UtilityCog)
    member = SimpleNamespace(
        bot=False,
        display_name="Tester",
        display_avatar=SimpleNamespace(url="https://example.com/avatar.png"),
        mention="@Tester",
        guild=SimpleNamespace(text_channels=[], roles=[]),
    )
    monkeypatch.setattr(
        "cogs.utility_cog.discord.utils.get",
        lambda items, id=None: (
            SimpleNamespace(mention="#rules")
            if id == 775210186364813372
            else None
        ),
    )
    await cog.on_member_join(member)


@pytest.mark.asyncio
async def test_utility_member_join_handles_missing_rules_and_role(monkeypatch):
    cog = UtilityCog.__new__(UtilityCog)

    async def send(*args, **kwargs):
        return None

    welcome_card = SimpleNamespace(send=send)
    welcome_chat = SimpleNamespace(send=send)
    member = SimpleNamespace(
        bot=False,
        display_name="Tester",
        display_avatar=SimpleNamespace(url="https://example.com/avatar.png"),
        mention="@Tester",
        guild=SimpleNamespace(text_channels=[], roles=[]),
    )
    monkeypatch.setattr(
        "cogs.utility_cog.discord.utils.get",
        lambda items, id=None: (
            welcome_card if id == 775210285853835265
            else welcome_chat if id == 820784545426964480
            else None
        ),
    )
    await cog.on_member_join(member)

    monkeypatch.setattr(
        "cogs.utility_cog.discord.utils.get",
        lambda items, id=None: (
            welcome_card if id == 775210285853835265
            else SimpleNamespace(mention="#rules")
            if id == 775210186364813372
            else welcome_chat if id == 820784545426964480
            else None
        ),
    )
    await cog.on_member_join(member)
