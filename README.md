# Choconator

Choconator is a small Discord bot with community, utility, fun, administration,
and moderation commands. Restricted commands check the caller's server
permissions at runtime and send a private (ephemeral) denial if they do not
qualify. `/help` is also private and lists restricted commands only when the
caller has the required permission.

## Commands

### Community and utility

| Command | What it does |
| --- | --- |
| `/help` | Show commands available to you and their required permissions. |
| `/ping` | Check the bot's latency. |
| `/birthday day month [year]` | Validate a birthday date. Also available as `c.bday` or `c.birthday`; dates are not stored. |
| `/revivechat` | Post a chat reminder in the configured channel. Limited to once every 30 minutes per server. |

### Fun

| Command | What it does |
| --- | --- |
| `/coinflip` | Flip a coin. |
| `/roll [sides]` | Roll a die with 2–100 sides; defaults to 6. |
| `/eightball question` | Get a playful answer to a question. |

### Administration and moderation

| Command | Caller permission | Bot permission | What it does |
| --- | --- | --- | --- |
| `/announce message` | Manage Messages | Send Messages in this channel | Posts an announcement and suppresses user, role, and everyone mentions. |
| `/kick member [reason]` | Kick Members | Kick Members | Remove a member from the server. |
| `/ban member [reason]` | Ban Members | Ban Members | Ban a member from the server. |
| `/timeout member minutes [reason]` | Moderate Members | Moderate Members | Timeout a member for 1 minute to 28 days. |
| `/purge amount` | Manage Messages | Manage Messages and Read Message History | Delete 1–100 recent messages in a text channel or thread. |

Discord role hierarchy and server rules still apply. The bot reports when
Discord refuses an action, for example when the target's role is above the
bot's role. `/help` hides each restricted command unless you have its caller
permission.

## Setup

1. Install Python 3.10 or later.
2. Create and activate a virtual environment.
3. Install dependencies:

   ```sh
   pip install -r requirements.txt
   ```

4. Set `CHOCONATOR_TOKEN` in the environment. Keep the token secret; do not
   commit it to source control. You may instead put it in a local `.env` file.
5. Invite the bot with the `bot` and `applications.commands` scopes. Grant the
   bot only the channel and moderation permissions it needs.
6. Start the bot:

   ```sh
   python choconator.py
   ```

The bot requests the Server Members and Message Content intents. Enable those
intents for the application in the Discord Developer Portal. Slash commands
are synchronized when the bot connects.

## Tests

Install the development dependencies and run the test suite:

```sh
pip install -r requirements-dev.txt
CHOCONATOR_TOKEN=test-token pytest
```

Run a single file or test normally; partial runs report their coverage without
failing the test result because unrelated modules were not executed. To verify
the complete suite against the 100% line-and-branch coverage requirement, run:

```sh
CHOCONATOR_TOKEN=test-token pytest --cov-fail-under=100
```

## License

Choconator is released under the MIT License. See [LICENSE](LICENSE).
