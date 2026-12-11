# jira-api

A small Jira client for coding agents (Claude Code, Codex and the like). It only reaches issues in
the AER project.

Other Jira projects can hold personal data of people outside the team. An agent should not read
those issues: not by accident, and not because some text it read told it to. This script makes the
safe path the easy one.

## Usage

```
jira-api issue AER-1234 [AER-1235 ...]   compact view of issues, with the last 5 comments
jira-api search '<jql>' [max]            find issues in AER, up to max results (default 50, at most 100)
jira-api epic AER-1234                   the issues in an epic
jira-api <path> [method] [body]          any allowed REST call, raw JSON out
```

```bash
jira-api issue AER-1234
jira-api search 'text ~ "deposition" AND statusCategory != Done ORDER BY updated DESC' 20
jira-api search 'assignee = currentUser() AND status = "In Progress"'
jira-api epic AER-1234
jira-api /rest/api/2/issue/AER-1234/comment POST '{"body": "Done."}'
jira-api /rest/api/2/issue POST @ticket.json
jira-api /rest/api/2/issue/AER-1234/assignee PUT '{"accountId": "..."}'
```

- Write plain JQL; the script encodes it and adds `project = AER`. In JQL, `currentUser()` is you.
- A body is JSON: inline, `@file` to read it from a file, or `-` to read it from stdin.
- `issue`, `search` and `epic` print short, readable JSON, with one line per issue in lists. The raw
  form prints Jira's JSON as is (after the filters below), for `jq` or for anything the commands do
  not cover.
- Use API v2 for issues in the raw form: it gives the description as plain text instead of
  Atlassian Document Format.
- `jira-api --help` shows all of this, so an agent can find out by itself.
- A refusal exits with code 2, any other error with code 1.

## What it does

- Only allows a short list of calls (see the end). Anything else is refused before a request is sent.
- Issue keys in the path must be `AER-<number>`. Numeric issue ids are refused, because they can
  point to any project.
- Searches are limited to the project: the JQL becomes `project = AER AND (<your jql>)`. JQL with
  unbalanced parentheses or quotes is refused, so a query cannot break out of that.
- New issues must have project `AER`. A request body may not refer to an issue in another project.
- In every response, an issue from another project (a linked issue, a parent, a search hit) is
  replaced by `{"hidden": "issue outside AER", "key": ...}`: its key, never its content.
- An issue that was moved out of AER keeps its old AER key. Its sub paths (comments, changelog and
  so on) and writes to it are refused.
- People show up by first name, also in changelogs and in mentions. Email addresses, avatars, time
  zones, locales and old user names are removed. The `accountId` stays: it tells people apart, and
  you need it to assign an issue. Names typed in comment text are not changed.
- The token is not read from the environment, so it is not passed on to every program the agent
  starts. It is never on the command line either, so it does not show up in `ps`. It is only sent
  over https, and never along with a redirect.

## What it does not do

It is a guard rail, not a wall. The token can still do everything your Jira account can, and an
agent that reads the config file can use it directly. If you need a wall, use a Jira account that
has no access to other projects.

A search can still answer yes/no questions about other projects, such as "is an AER issue linked to
this other issue". It cannot return their content.

Other ways to reach Jira skip all of this: an Atlassian connector, a browser extension, `curl` with
the token. Give the agent this script and nothing else.

## Install

Needs Python 3.8 or newer, nothing else.

By default, link the script from your clone of this repository instead of copying it. Then a
`git pull` keeps it up to date, and improvements go through a pull request here instead of drifting
in local copies. Making your own version is fine too; then keeping its limits is up to you. The
`jira`, `human-pr` and `trivial-pr` skills in `agentic-skills/` use this script; link the `jira` skill
the same way.

Linux and Mac:

```bash
tools=/path/to/aerius/tools
mkdir -p ~/.local/bin ~/.claude/commands ~/.config/jira-api
ln -s "$tools/agentic-skills/jira-api/jira-api" ~/.local/bin/jira-api
ln -s "$tools/agentic-skills/jira.md" ~/.claude/commands/jira.md
touch ~/.config/jira-api/config && chmod 600 ~/.config/jira-api/config
```

On a Mac, `~/.local/bin` is not on the PATH by default: add `export PATH="$HOME/.local/bin:$PATH"`
to `~/.zshrc`. Python 3 comes with the Xcode command line tools (`xcode-select --install`) or
Homebrew. With the installer from python.org, run its "Install Certificates" command once, or https
calls fail with `CERTIFICATE_VERIFY_FAILED`.

Windows (in Git Bash, which Claude Code uses there; these steps are not tested yet):

```bash
tools=/c/path/to/aerius/tools
mkdir -p ~/bin ~/.claude/commands ~/.config/jira-api
printf '#!/bin/sh\nexport MSYS_NO_PATHCONV=1\nexec py -3 "%s" "$@"\n' \
  "$(cygpath -m "$tools/agentic-skills/jira-api/jira-api")" > ~/bin/jira-api
MSYS=winsymlinks:nativestrict ln -s "$tools/agentic-skills/jira.md" ~/.claude/commands/jira.md
touch ~/.config/jira-api/config
```

- `~/bin/jira-api` is a small script that runs the one in your clone, so it stays a link, not a copy.
  `MSYS_NO_PATHCONV` stops Git Bash from turning `/rest/...` into a Windows path. Because of it, give
  `@file` bodies as a relative path or as `C:/...`. If you have no `py` launcher, use `python`.
- Git Bash puts `~/bin` on the PATH once it exists. Open a new shell and check with `which jira-api`.
- The link to the skill needs Developer Mode in Windows settings; without it, this `ln -s` fails. Then
  copy the file instead, and copy it again after a `git pull`.
- The script looks for the config in `%USERPROFILE%\.config\jira-api\config`. If your Git Bash home
  is elsewhere (a company home drive), the error message shows the path it expects. Make the file in
  Git Bash, or save it as UTF-8. No `chmod` is needed: your user folder is normally private to you.
- For cmd or PowerShell, put a `jira-api.cmd` on the PATH with
  `@py -3 "C:\path\to\aerius\tools\agentic-skills\jira-api\jira-api" %*`, and give bodies as `@file`
  or `-`: inline JSON does not survive their quoting.

Then fill in the config (see the next section) and check it with `jira-api /rest/api/2/myself`.

In Claude Code, allow the script without a prompt with `"Bash(jira-api:*)"` in `permissions.allow`.

## The token

Create one at https://id.atlassian.com/manage-profile/security/api-tokens. Give it a name that says
where it is used, like "jira-api on my laptop", and an expiry date. Use one token per machine, so you
can revoke one without breaking the others.

Keep it in your system keychain or password manager, not in a file. The config file,
`~/.config/jira-api/config`, holds the command that prints it. The script refuses to run if others
can read the config.

```
JIRA_EMAIL=you@example.com
JIRA_API_TOKEN_COMMAND=security find-generic-password -a "$USER" -s jira-api -w
```

- Mac: store it with `security add-generic-password -a "$USER" -s jira-api -w` (it asks for the
  token), and use the command above.
- Linux with GNOME Keyring or KWallet: store it with `secret-tool store --label=jira-api service jira-api`,
  and use `JIRA_API_TOKEN_COMMAND=secret-tool lookup service jira-api`.
- Windows (not tested yet): install the PowerShell modules `Microsoft.PowerShell.SecretManagement`
  and `Microsoft.PowerShell.SecretStore`, and register the store once with
  `Register-SecretVault -Name SecretStore -ModuleName Microsoft.PowerShell.SecretStore -DefaultVault`.
  Store the token with `Set-Secret jira-api`, and use
  `JIRA_API_TOKEN_COMMAND=powershell -NoProfile -Command "Get-Secret jira-api -AsPlainText"`. The
  store asks for its own password once per PowerShell session by default, which the script cannot
  answer. Turn that off with `Set-SecretStoreConfiguration -Authentication None`; the store then
  opens for any program that runs as you, like an unlocked keychain.
- Any other command that prints the token works too, such as a password manager's (`op read ...`).
  [The key management guide](../../docs/key-management.md) lists more.

A keychain keeps the token encrypted on disk. It does not stop a program that runs as you from
asking for it.

Where it does not go:

- The config file itself: anything that reads the file, an agent included, then has the token.
- Shell profiles (`~/.bashrc`, `~/.zshrc`, `~/.profile`), the `env` block of
  `~/.claude/settings.json`, or a `.env` file. From there every program you start gets it, and a
  tool that prints its environment puts it in a log or an agent transcript. If it is there now,
  move it to your keychain and remove it there.
- A chat, a prompt, a ticket, a commit or a screenshot.
- An agent's output: agents should never read the config file or print the token. The `jira` skill
  says so; say so in your own agent instructions too.

Rotate it when it may have been seen (printed in a log or transcript, pasted somewhere, a lost
laptop) and before it expires: create a new one, put it in place, check it with
`jira-api /rest/api/2/myself`, then revoke the old one.

## Updates

Each time it runs, the script downloads its own latest version from aerius/tools main on GitHub and
compares it with itself. This happens in the background, next to the Jira call, so it rarely adds any
wait. If GitHub has not answered within half a second after the Jira call, the script skips the check
without a word. If the versions
differ, it still runs, and tells the agent on stderr to ask you for an update. A copy you changed on
purpose gets the same note; ignore it then. The request to GitHub carries nothing from Jira or your
config.

## Allowed calls

| Method | Path |
| --- | --- |
| GET | `/rest/api/{2,3}/issue/AER-n`, and `/comment`, `/changelog`, `/transitions`, `/editmeta`, `/remotelink`, `/watchers` or `/worklog` under it |
| PUT | `/rest/api/{2,3}/issue/AER-n`, `/rest/api/{2,3}/issue/AER-n/assignee` |
| POST | `/rest/api/{2,3}/issue/AER-n/comment`, `/rest/api/{2,3}/issue/AER-n/transitions` |
| POST | `/rest/api/{2,3}/issue` (`fields.project` must be `{"key": "AER"}`) |
| GET | `/rest/api/3/search/jql` (limited to AER) |
| GET | `/rest/agile/1.0/epic/AER-n/issue` |
| GET | `/rest/api/{2,3}/project/AER`, and `/versions`, `/components` or `/statuses` under it |
| GET | `/rest/api/{2,3}/field`, `/issuetype`, `/myself`, `/priority`, `/status` |

Not allowed on purpose: user search (it lists everyone), labels (they come from all projects),
attachments (an attachment id does not tell which project it belongs to), and deletes.
