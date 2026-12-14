# Key management

How to handle API keys, tokens and passwords: on your own machine, around AI agents, and in CI.
Like the rest of this repository, this is what we consider good practice. It is not a rule that
anyone enforces.

Systems differ, and so do the ways people store keys. Use what fits your system and your habits:
the commands below are one way that works on each system, not the only way. jira-api and
jenkins-api in this repository read their key from the environment. How it gets there is up to you;
this guide shows ways that keep it out of your shell. In a hurry?
[Set up a tool's key](#set-up-a-tools-key) is the five-step version.

## In short

- Keep keys in your system keychain or a password manager, and let tools ask it for the key when
  they need it. This guide shows how, per system.
- Avoid putting keys in shell profiles, a `.env` file in your home folder or agent settings: from
  there they reach every program you start, or every agent session.
- Give a key only to the program that needs it, at the moment it runs.
- Keep keys off command lines, and out of logs, chats, tickets and commits.
- Use one key per purpose and per machine, with as few rights as will do and an expiry date.
- If a key may have been seen where it should not have been, rotate it. Deleting the place where
  it was seen is not enough.
- If you leak a key by accident, say so. Nobody is blamed for it. What matters is that it does no
  harm and does not happen again.

## Why AI agents raise the stakes

An agent sends everything it reads to the model provider: files, command output, logs. Its session
transcript is also kept on your disk. A key that an agent has seen has left your machine.

That happens easily, without the agent doing anything wrong:

- A command that prints the environment: `env`, `printenv`, `set`, a debug print of all settings,
  or a tool that lists its configuration (`npx cypress info` prints every `CYPRESS_*` variable).
  Every key exported in your shell profile comes along.
- Reading a config or `.env` file to check a setting, or to find out why a tool fails.
- A script that echoes its commands with the key in them (`set -x`, `curl -v`).
- A CI log, fetched to find out why a build failed.
- A key pasted into the chat to get something working.

The fix is to keep keys out of the agent's reach, not to trust it to look away.

## Where to keep keys

Use the store your system already has. A tool, or you, asks it for the key when it is needed.

| System | Store a key (it asks for the value) | Print it, for a tool |
| --- | --- | --- |
| macOS | `security add-generic-password -U -a "$USER" -s NAME -w` | `security find-generic-password -a "$USER" -s NAME -w` |
| Linux with a desktop keyring (GNOME Keyring, KWallet) | `secret-tool store --label=NAME service NAME` | `secret-tool lookup service NAME` |
| Linux without a desktop keyring (systemd 256 or newer) | `systemd-ask-password -n \| systemd-creds encrypt --user --name=NAME - ~/.config/credstore.encrypted/NAME` | `systemd-creds decrypt --user --name=NAME ~/.config/credstore.encrypted/NAME -` |
| Windows (Python `keyring`) | `py -3 -m keyring set NAME key` | `py -3 -m keyring get NAME key` |

On macOS over SSH the login keychain is normally locked. Unlock it first with
`security unlock-keychain`, or run the tool from a desktop session.

On Linux, `secret-tool` may need installing first: the package is `libsecret-tools` on Debian and
Ubuntu, and `libsecret` on Fedora and Arch. It needs a keyring that is running and unlocked, which
your desktop login normally gives you. Over SSH, or on a machine without a desktop, there is none:
use the `systemd-creds` row there. Create its folder once with
`mkdir -p ~/.config/credstore.encrypted`. The `systemd-creds` store is bound to the machine: on a
new machine, store the keys again. Check your systemd version with `systemctl --version`. On an
older system, or one without systemd (some containers, WSL), use a password manager with a
command-line tool, or keep the key in a file that only you can read (see "Giving a key to a
program").

On Windows, `keyring` is a Python package that keeps keys in Windows Credential Manager. Install it
once with `py -3 -m pip install --user keyring` (if you have no `py` launcher, write `python`
instead of `py -3` here and in every `keyring` line below). `key`
is a fixed word, not your key: `keyring` asks for the key itself. Run the `set` command in
PowerShell or Command Prompt; in Git Bash the prompt may not work. `keyring` also works on macOS
and Linux, where it uses the Keychain and the Secret Service.

PowerShell's SecretStore (`Set-Secret NAME`, `Get-Secret NAME -AsPlainText`) is another choice on
Windows, but it fits tools poorly. By default the store has its own password, and it is locked again
in every new PowerShell session. A tool starts a new session on every run, and when an agent runs
the tool, nobody is there to type the password. You can turn the password off with
`Set-SecretStoreConfiguration -Authentication None`, but Microsoft says not to do that with
important secrets. Microsoft also no longer adds features to these modules. If you use it anyway,
install `Microsoft.PowerShell.SecretManagement` and `Microsoft.PowerShell.SecretStore` and register
the store once:
`Register-SecretVault -Name SecretStore -ModuleName Microsoft.PowerShell.SecretStore -DefaultVault`.
From Git Bash or a script, print a key with
`powershell -NoProfile -Command "Get-Secret NAME -AsPlainText"` (`pwsh` if you installed the modules
in PowerShell 7).

A password manager with a command-line tool works the same way: 1Password (`op read`), Bitwarden
(`bw get password`), `pass` and others. Check how it unlocks. Some keep the unlocked session in an
environment variable (Bitwarden's `BW_SESSION`), which is again a key in the environment. When an
agent runs the tool, you can still answer a system dialog (Touch ID, Windows Hello), but not a
prompt in the terminal.

A keychain keeps the key encrypted on disk. It does not stop a program that runs as you from asking
for it. It stops accidents, not attacks.

Places that are easy, but where keys leak more:

- Shell profiles (`.bashrc`, `.zshrc`, `.profile`, the PowerShell `$PROFILE`). Every program you
  start gets every key, including every agent and everything it runs.
- On Windows, user environment variables (for example set with `setx`). Same effect.
- Agent settings that set environment variables, such as `env` in Claude Code's `settings.json`.
  Same problem, for every agent session.
- A `.env` file in your home folder that your shell loads.

Project `.env` files are normal for local development. Keep them out of git (in `.gitignore`, with a
committed `.env.example` that holds placeholders), make them readable only by you
(`chmod 600 .env`), and prefer test or development keys in them. An agent that works in that
project can read them.

## Giving a key to a program

From best to good enough:

1. The program asks your store itself, through a setting that holds the command which prints the
   key, not the key. Git credential helpers and the AWS CLI's `credential_process` work like this.
   The key is then never in a plain file or in the environment.
2. You give the program the key for one command only, fetched from your store at the moment it runs
   (see below). jira-api and jenkins-api work this way: they read the key from their environment,
   and leave how it gets there to you.
3. The key itself in a file that only you can read, such as the program's config. This works, and
   some people choose it on purpose. The cost: the key sits on disk unencrypted, and anything that
   reads the file sees it. That includes an agent that opens the file to find out why the tool
   fails, a natural step for an agent that wants to help.

For a tool that an agent runs, the agent should run only the tool, and you allow only that tool.
With the first way that comes for free. With the second, put the store lookup in a small wrapper
with the tool's name (see "Set up a tool's key"), so the agent runs `jira-api ...` and never the
store command itself.

For one command only:

```bash
SYNC_TOKEN="$(secret-tool lookup service SYNC_TOKEN)" ./sync-issues
```

The key goes into that one process, not into your shell. If you do this often, a small wrapper
keeps it short: `with-secrets SYNC_TOKEN -- ./sync-issues`.

```bash
#!/usr/bin/env bash
# with-secrets NAME... -- command: run the command with the named keys in its environment only.
set -euo pipefail
while [ "$1" != "--" ]; do
  value=$(secret-tool lookup service "$1")
  export "$1=$value"
  shift
done
shift
exec "$@"
```

Swap `secret-tool lookup service` for the print command of your own store. A wrapper like this is
handy for you, but think twice before you allow an agent to run it: with it, the agent can hand any
stored key to any command.

Keep the key itself off command lines: `curl -u user:key`, `--password=...`,
`docker run -e KEY=value`, `mvn -Dpassword=...`. Other programs can see command lines, they end up
in your shell history, and CI prints them. Pass the key through the environment, a file or standard
input instead. For curl, read the header from a file:
`curl -H @<(printf 'Authorization: Bearer %s\n' "$TOKEN") ...`. For docker, `-e KEY` without a value
takes it from the environment.

To check a key, check its length instead of printing it: `echo ${#TOKEN}`.

## Set up a tool's key

The example is jira-api, which reads `JIRA_EMAIL` and `JIRA_API_TOKEN` from its environment. For
jenkins-api the settings are `JENKINS_URL`, `JENKINS_USER` and `JENKINS_API_TOKEN`, and the check is
`jenkins-api jobs`. Other tools that read a key from the environment work the same way.

1. Make a new key at the service. Name it after where it lives ("jira-api on my laptop") and give it
   an expiry date if the service offers one.
2. Store it under the name `jira-api`, with the store command for your system from the table above.
   Paste the key when the store asks for it.
3. Instead of linking the script itself, put a small wrapper on your PATH under the tool's name,
   for example `~/.local/bin/jira-api`, that fetches the key and then runs the script from your
   clone:

   ```sh
   #!/bin/sh
   JIRA_API_TOKEN=$(secret-tool lookup service jira-api) || exit 1
   export JIRA_API_TOKEN JIRA_EMAIL=you@example.com
   exec /path/to/aerius/tools/agentic-skills/jira-api/jira-api "$@"
   ```

   Swap `secret-tool lookup service jira-api` for the print command of your system from the table,
   and make the file executable (`chmod +x`). On Windows, add the first two lines to the
   `~/bin/jira-api` file from the tool's README.
4. Check it: `jira-api /rest/api/2/myself`.
5. If the key was somewhere else before, such as your shell profile, remove it there and revoke that
   old key at the service.

The agent still runs only `jira-api ...`. It never sees the key or the store command. When you move
a key this way, you never copy the old one anywhere, and if something saw the old key, it no longer
works. Do it yourself rather than through an agent: an agent that moves a key has to read it.

## Agents

- Keep keys out of the chat. If an agent needs one, store it and give the agent a command or a tool
  that uses it.
- Prefer a small tool that does one job with the key inside it (only reads, only one project) over
  handing the agent a raw key or a general-purpose client.
- Use read-only or narrowly scoped tokens for agent tools, where the service offers them.
- Tell your agent, in its instructions, not to print a key or its environment, and to bring any key
  problem to you. If a tool says something about its key, the agent passes it on and
  stops there.
- Keep agents away from your stores. In Claude Code, add deny rules to `~/.claude/settings.json`
  (other agent tools have similar settings):

```json
{
  "permissions": {
    "deny": [
      "Read(~/.env)",
      "Read(**/.env)",
      "Bash(env)",
      "Bash(printenv *)",
      "Bash(secret-tool lookup *)",
      "Bash(security find-generic-password *)",
      "Bash(systemd-creds decrypt *)",
      "Bash(py -3 -m keyring get *)"
    ]
  }
}
```

Drop `Read(**/.env)` if you want agents to read your project `.env` files. Add a line for any
file that holds a key, and for the print command of your own store if it is not listed (for
example `Bash(op read *)` or `Bash(python -m keyring get *)`).

These rules match command patterns, so a command written another way can still get through
(`bash -c env`, `/usr/bin/env`). A `PreToolUse` hook that checks the whole command text closes more
of those gaps. Neither is a wall: a program that runs as you can read what you can read. They stop
accidents, and accidents are most of the risk.

## CI

Secrets never go in logs. Build logs are kept for a long time and read by many people, and more and
more by agents.

Masking (Jenkins shows bound credentials as `****`) helps, but it is not a fix. It misses a secret
that changed on the way (base64, URL-encoded, part of a longer string), and any secret it was not
told about. Keep secrets out of the log at the source.

Common sources:

- Shell tracing (`set -x`) while a secret is in a variable, for example in a loop that reads
  settings.
- Printing a generated config file that contains secrets.
- Command lines with secrets in them (see above), echoed by the CI tool or by tracing.
- Test tools and build plugins that print their configuration.

Fixes:

- Bind secrets with the CI's credentials feature (Jenkins `withCredentials`) instead of plain
  environment variables.
- Run the lines that handle secrets without tracing, for example in a subshell that starts with
  `set +x`.
- Write a secret to a file with mode 600 and pass the file's path.
- Do not `cat` a file that holds secrets, not even to debug.

If a secret was in a log, rotate it. Old builds keep their logs.

## Scope and lifetime

- One key per purpose and per machine, named after where it lives ("jira-api on my laptop"). You
  can then revoke one without breaking the rest, and you know what to rotate.
- As few rights as will do: read-only where you can, and a separate account for automation.
- An expiry date, where the service allows one. Rotating then becomes routine instead of an
  emergency.
- Where a service offers short-lived credentials (a sign-in that renews itself, tokens that expire
  within hours), prefer them. They limit the harm wherever the key ends up.
- Team keys live in the team's secret store (CI credentials, a cloud secret manager), not in
  personal files. Copy one to your machine only if you need it there.

## When a key leaks

A leak is any place the key was seen where it should not have been: an agent transcript, a CI log, a
chat, a ticket, a screenshot, a commit (even one that was removed later).

Leaks happen by accident, to careful people too. Avoid them, but once one has happened, two things
matter: that it has no bad consequences, and that it does not happen again. Both start with someone
saying so.

So if you leak a key, or think you might have, say so. Nobody is blamed for an accidental leak, and
there are no penalties for it. Saying so is what helps most, and the sooner the better: a leak that
nobody knows about cannot be fixed. Whoever hears about it helps to resolve it, then looks at how it
happened, not at who did it. We borrow this from the safety culture of nuclear power plants, where
honest mistakes are reported rather than punished, so that everyone learns from them.

1. Rotate first. Make a new key, put it where it is used, check that it works, then revoke the old
   one. If the key is not yours, tell its owner now, so they can rotate it.
2. Tell the team, in a private channel, not in a public issue or pull request: which key, where it
   was seen, and whether it has been rotated. Others can then check for the same leak. A public
   note about a key that still works points people to it.
3. Then clean up the copies: old files, backups, scratch files. Deleting a transcript or a log does
   not undo what was already sent. That is why rotating comes first.
4. Find out how it leaked and fix that, so the new key does not go the same way. If it was easy to
   do once, it is easy for anyone: change the tool, the script, the pipeline or this guide, not
   only your own habits.

## Check your own machine

List the key names (not the values) in your shell profiles and agent settings, and the tool config
files that hold a key itself:

```bash
grep -HnoE '[A-Z_]*(KEY|TOKEN|SECRET|PASSWORD)[A-Z_]*' ~/.bashrc ~/.zshrc ~/.profile ~/.claude/settings.json 2>/dev/null
grep -lE '^ *[A-Z_]*(KEY|TOKEN|SECRET|PASSWORD) *= *[^ ]' ~/.config/*/config 2>/dev/null
```

The second line prints only file names, and lines with a `_COMMAND` setting do not match. On
Windows, in PowerShell:

```powershell
Select-String -CaseSensitive '[A-Z_]*(KEY|TOKEN|SECRET|PASSWORD)[A-Z_]*' $PROFILE -ErrorAction SilentlyContinue | ForEach-Object { $_.Matches.Value }
[Environment]::GetEnvironmentVariables('User').Keys | Where-Object { $_ -match 'KEY|TOKEN|SECRET|PASSWORD' }
```

Other tools keep keys in their own files too, such as `~/.git-credentials`, `~/.npmrc`,
`~/.docker/config.json` and `~/.aws/credentials`. Most of them can use your keychain instead; their
documentation shows how.

If you find a key in a shell profile or a tool's config, the steps in "Set up a tool's key" replace
it with a new one in your store, without showing the old one. Make any file that still holds a key
readable only by you (`chmod 600`).
