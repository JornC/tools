# Key management

How to handle API keys, tokens and passwords: on your own machine, around AI agents, and in CI.
Like the rest of this repository, this is what we consider good practice. It is not a rule that
anyone enforces.

## In short

- Keep keys in your system keychain or password manager. Not in shell profiles, not in a `.env`
  file in your home folder, not in agent settings.
- Give a key only to the program that needs it, at the moment it runs.
- Never put a key on a command line, in a log, in a chat, in a ticket or in a commit.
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
- Reading a config or `.env` file to check a setting.
- A script that echoes its commands with the key in them (`set -x`, `curl -v`).
- A CI log, fetched to find out why a build failed.
- A key pasted into the chat to get something working.

The fix is to keep keys out of the agent's reach, not to trust it to look away.

## Where to keep keys

Use the store your system already has. A tool, or you, asks it for the key when it is needed.

| System | Store a key (it asks for the value) | Print it, for a tool |
| --- | --- | --- |
| macOS | `security add-generic-password -a "$USER" -s NAME -w` | `security find-generic-password -a "$USER" -s NAME -w` |
| Linux with GNOME Keyring or KWallet | `secret-tool store --label=NAME service NAME` | `secret-tool lookup service NAME` |
| Linux without a keyring (systemd 256 or newer) | `systemd-creds encrypt --user --name=NAME - ~/.config/credstore.encrypted/NAME`, then type the value and press Ctrl-D | `systemd-creds decrypt --user --name=NAME ~/.config/credstore.encrypted/NAME -` |
| Windows | `Set-Secret NAME` | `Get-Secret NAME -AsPlainText` |

On Windows the two commands come from the PowerShell modules `Microsoft.PowerShell.SecretManagement`
and `Microsoft.PowerShell.SecretStore`; Windows has no built-in command that prints a stored secret.
After installing them, register the store once:
`Register-SecretVault -Name SecretStore -ModuleName Microsoft.PowerShell.SecretStore -DefaultVault`.
A password manager with a command-line tool, such as 1Password (`op read`) or Bitwarden
(`bw get password`), works the same way.

A keychain keeps the key encrypted on disk. It does not stop a program that runs as you from asking
for it. It stops accidents, not attacks. A `systemd-creds` store is also bound to the machine: on a
new machine, store the keys again.

Where not to keep keys:

- Shell profiles (`.bashrc`, `.zshrc`, `.profile`, the PowerShell `$PROFILE`). Every program you
  start gets every key, including every agent and everything it runs.
- Agent settings that set environment variables, such as `env` in Claude Code's `settings.json`.
  Same problem, for every agent session.
- A `.env` file in your home folder that your shell loads.

Project `.env` files are normal for local development. Keep them out of git (in `.gitignore`, with a
committed `.env.example` that holds placeholders), make them readable only by you (`chmod 600 .env`),
and prefer test or development keys in them. An agent that works in that project can read them.

## Giving a key to a program

Best: the program fetches the key itself, through a setting that holds the command which prints the
key rather than the key, for example `TOKEN_COMMAND=secret-tool lookup service jira`. The key then
never sits in a file or in the environment.

Next best: set it for one command only.

```bash
JIRA_API_TOKEN="$(secret-tool lookup service JIRA_API_TOKEN)" ./sync-issues
```

The key goes into that one process, not into your shell. If you do this often, a small wrapper
keeps it short: `with-secrets JIRA_API_TOKEN -- ./sync-issues`.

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

Swap `secret-tool lookup service` for the print command of your own store.

Never:

- On the command line itself: `curl -u user:key`, `--password=...`, `docker run -e KEY=value`,
  `mvn -Dpassword=...`. Other programs can see command lines, they end up in your shell history, and
  CI prints them. Pass the key through the environment, a file or standard input instead. For curl,
  read the header from a file: `curl -H @<(printf 'Authorization: Bearer %s\n' "$TOKEN") ...`. For
  docker, `-e KEY` without a value takes it from the environment.
- Printed to check it. Check its length instead: `echo ${#TOKEN}`.

## Agents

- Do not paste keys into the chat. If an agent needs one, store it and give the agent a command or
  a tool that uses it.
- Prefer a small tool that does one job with the key inside it (only reads, only one project) over
  handing the agent a raw key or a general-purpose client.
- Use read-only or narrowly scoped tokens for agent tools, where the service offers them.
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
      "Bash(security find-generic-password *)"
    ]
  }
}
```

Drop `Read(**/.env)` if you want agents to read your project `.env` files.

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

List the key names (not the values) in your shell profiles and agent settings:

```bash
grep -HnoE '[A-Z_]*(KEY|TOKEN|SECRET|PASSWORD)[A-Z_]*' ~/.bashrc ~/.zshrc ~/.profile ~/.claude/settings.json 2>/dev/null
```

Move what you find to your keychain. Make any file that still holds a key readable only by you
(`chmod 600`).
