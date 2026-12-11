# jenkins-api

A small, read-only Jenkins client for coding agents (Claude Code, Codex and the like). It reads jobs,
builds, logs, test results and the queue. It cannot start, stop or change anything.

It does not mask secrets. When a log holds what looks like a secret, it raises an alarm instead. See
[Secrets in logs](#secrets-in-logs).

## Usage

```
jenkins-api jobs [folder]                   jobs and their status, one per line
jenkins-api builds JOB [count]              the last builds of a job (default 10, at most 100)
jenkins-api build JOB [build]               one build: result, cause, commits, test counts
jenkins-api stages JOB [build]              pipeline stages, and the steps that failed
jenkins-api steplog JOB build node [lines]  the end of one step's log (default 100 lines, or all)
jenkins-api tests JOB [build]               failed tests, with their error
jenkins-api log JOB [build [lines]]         the end of the console log (default 200 lines, or all)
jenkins-api queue                           builds waiting to start
jenkins-api <path>                          any allowed GET, raw out
```

```bash
jenkins-api jobs
jenkins-api builds MY-JOB 5
jenkins-api stages MY-JOB lastFailed
jenkins-api steplog MY-JOB 123 41
jenkins-api tests MY-JOB 123
jenkins-api log MY-FOLDER/PR-123 last all | grep -n -i error
jenkins-api '/job/MY-JOB/api/json?tree=builds[number,result]{0,5}'
```

- `JOB` is a job name as `jobs` shows it. For a job in a folder, such as a branch or pull request of
  a multibranch job, put the folder in front: `FOLDER/NAME`.
- `build` is a number, or `last` (the default), `lastFailed`, `lastSuccessful` or `lastCompleted`.
- To find why a build failed: `stages` shows the failed step and its node id, and `steplog` shows
  the log of that one step. That is often all you need, and much shorter than the whole log.
- The commands print short JSON, with one line per item in lists. `log` and `steplog` print plain
  text. The raw form takes Jenkins paths and prints Jenkins' JSON as is (after the checks below).
- `jenkins-api --help` shows all of this, so an agent can find out by itself.
- Exit codes: 3 for a secret alarm, 2 for a refusal, 1 for any other error.

## Secrets in logs

A secret in a build log is a fault in the build. Masking it hides the fault: the log looks fine, and
the secret stays in it, readable by everyone who opens the log some other way. A mask is also a list
of patterns, and nobody can tell whether that list is up to date. So this script does not mask.

When it finds what looks like a secret, it shows none of that log. It raises an alarm instead: which
job, which build, which lines, and what kind of secret, never the value. The fix is at the source:
stop printing it, rotate it, remove the builds that hold it, and tell the team. Nobody is at fault.
This is expected to happen, and each time it does, one more way for it to happen gets closed.

In detail:

- `log`, `steplog` and the raw log paths check the whole log, not only the lines you asked for. With
  any finding, nothing of the log is printed. The alarm goes to stderr, so a `| grep` cannot swallow
  it, and the exit code is 3.
- In a JSON answer, only a field with a finding is held back. It shows as `[withheld]`, the rest of
  the answer is printed, and the same alarm follows, with exit code 3. Fields are separate, so one
  finding says little about the next field.
- The alarm comes back on every call, until the build is clean or gone. There is no ignore list, no
  snooze and no override. A false alarm is fixed with a pull request on the rule.
- The alarm lists the steps: tell the user, never try to see the value, fix what printed it, rotate
  the secret, remove the builds that hold it, and tell the team in a private channel.
- When Jenkins itself hid a secret as `****`, the log is shown, with a note. It still means a step
  printed a secret it was given, and that step should stop doing so. Jenkins only hides the exact
  value it knows.

What it looks for:

- The value of a secret-looking name: password, secret, token, api key, access key, private key,
  credential, authorization, basic auth, and names with `PASS` or `PWD` as a word. A name that ends
  in a word like `id`, `url`, `file` or `name` is about a secret, not the secret, and is skipped.
- A shell trace that sets a value on a name it does not show, such as `ARRAY[${NAME}]=value`.
- Authorization, api key and cookie headers; a user and password in a URL or for `curl -u`.
- Known token shapes: AWS access key ids, GitHub, Slack, Atlassian, Google and npm tokens, JSON web
  tokens, private key blocks.

Empty values, `true`/`false`/`null`, variable references like `$X` and `****` do not count.

What it does not do: the alarm is a set of rules, and a secret that matches no rule is shown. It
then goes to whoever runs the agent's model. The alarm makes a broken build loud; it is not what
keeps secrets safe. Keeping them out of build logs is.

The rules live in `secret_alarm.py`, next to the script, kept apart from the client. They can be
changed there, or taken out whole, without touching the rest.

## What it does

- Only allows GET, and only a short list of paths (see the end). Anything else is refused before a
  request is sent. Paths with `.` or `..` segments are refused too.
- It does not reach workspace files, artifacts, environment variables, job configuration or the
  script console. Those places hold secrets by design. Not going there is not masking.
- People show up by first name. Email addresses show up as `[email]`, and user ids and profile links
  are removed. That is privacy care, the same as in jira-api; it hides nothing that is broken.
- The token is not read from the environment, so it is not passed on to every program the agent
  starts. It is never on the command line either, so it does not show up in `ps`. It is only sent
  over https, and never along with a redirect.

## What it does not do

It is a guard rail, not a wall. The token can do everything your Jenkins account can, and an agent
that reads the config file can use it directly. If you need a wall, use a Jenkins account that can
only read.

Other ways to reach Jenkins skip all of this: a browser extension, `curl` with the token, the Jenkins
CLI. Give the agent this script and nothing else.

## Install

Needs Python 3.8 or newer, nothing else. `jenkins-api` and `secret_alarm.py` belong together: keep
them in the same folder.

By default, link the script from your clone of this repository instead of copying it. Python follows
the link and finds `secret_alarm.py` next to it. A `git pull` then keeps both up to date, and
improvements go through a pull request here instead of drifting in local copies. Making your own
version is fine too; then keeping its limits is up to you. Link the `jenkins` skill in
`agentic-skills/` the same way.

Linux and Mac:

```bash
tools=/path/to/aerius/tools
mkdir -p ~/.local/bin ~/.claude/commands ~/.config/jenkins-api
ln -s "$tools/agentic-skills/jenkins-api/jenkins-api" ~/.local/bin/jenkins-api
ln -s "$tools/agentic-skills/jenkins.md" ~/.claude/commands/jenkins.md
touch ~/.config/jenkins-api/config && chmod 600 ~/.config/jenkins-api/config
```

The Mac notes in `../jira-api/README.md` apply here too (`~/.local/bin` on the PATH, Python and its
certificates).

Windows (in Git Bash, which Claude Code uses there; these steps are not tested yet):

```bash
tools=/c/path/to/aerius/tools
mkdir -p ~/bin ~/.claude/commands ~/.config/jenkins-api
printf '#!/bin/sh\nexport MSYS_NO_PATHCONV=1\nexec py -3 "%s" "$@"\n' \
  "$(cygpath -m "$tools/agentic-skills/jenkins-api/jenkins-api")" > ~/bin/jenkins-api
MSYS=winsymlinks:nativestrict ln -s "$tools/agentic-skills/jenkins.md" ~/.claude/commands/jenkins.md
touch ~/.config/jenkins-api/config
```

`MSYS_NO_PATHCONV` stops Git Bash from turning `/job/...` into a Windows path. The other Windows notes
in `../jira-api/README.md` apply here too.

Then fill in the config (see the next section) and check it with `jenkins-api jobs`.

In Claude Code, allow the script without a prompt with `"Bash(jenkins-api:*)"` in `permissions.allow`.

## The token

Create one in Jenkins: open your user (top right), then Security, then API Token, then Add new token.
Give it a name that says where it is used, like "jenkins-api on my laptop". Use one token per
machine, so you can revoke one without breaking the others.

Keep it in your system keychain or password manager, not in a file. The config file,
`~/.config/jenkins-api/config`, holds the command that prints it. The script refuses to run if
others can read the config.

```
JENKINS_URL=https://jenkins.example.org
JENKINS_USER=your-jenkins-user-id
JENKINS_API_TOKEN_COMMAND=security find-generic-password -a "$USER" -s jenkins-api -w
```

- Mac: store it with `security add-generic-password -a "$USER" -s jenkins-api -w` (it asks for the
  token), and use the command above.
- Linux with GNOME Keyring or KWallet: store it with
  `secret-tool store --label=jenkins-api service jenkins-api`, and use
  `JENKINS_API_TOKEN_COMMAND=secret-tool lookup service jenkins-api`.
- Windows (not tested yet): store it with `Set-Secret jenkins-api`, and use
  `JENKINS_API_TOKEN_COMMAND=powershell -NoProfile -Command "Get-Secret jenkins-api -AsPlainText"`.
  The module setup and the store password are covered in `../jira-api/README.md`.
- Any other command that prints the token works too, such as a password manager's (`op read ...`).
  [The key management guide](../../docs/key-management.md) lists more.

Where it does not go: the config file itself, shell profiles, the `env` block of
`~/.claude/settings.json`, a `.env` file, a chat, a ticket, a commit or a screenshot. Agents should never read the config file or print the
token. The reasons are the same as for jira-api; see `../jira-api/README.md`.

Rotate it when it may have been seen, and from time to time: create a new one, put it in place, check
it with `jenkins-api jobs`, then revoke the old one.

## Updates

Each time it runs, the script downloads its own latest version and that of `secret_alarm.py` from
aerius/tools main on GitHub, and compares them with the local files. This happens in the background,
next to the Jenkins call, so it rarely adds any wait. If GitHub has not answered within half a second
after the Jenkins call, the script skips the check without a word. If a file differs, it still runs,
and tells the agent on stderr to ask you for an update. A copy you changed on purpose gets the same
note; ignore it then. The request to GitHub carries nothing from Jenkins or your config.

## Allowed calls

All GET.

| Path | |
| --- | --- |
| `/api/json`, `/queue/api/json`, `/view/NAME/api/json` | jobs, the queue, a view |
| `/job/NAME[/job/NAME...]/api/json` | a job or folder |
| `.../BUILD/api/json`, `.../BUILD/testReport/api/json` | a build, its test report |
| `.../BUILD/consoleText` | a build's log |
| `.../BUILD/wfapi/describe` | pipeline stages |
| `.../BUILD/execution/node/ID/wfapi/describe` or `/wfapi/log` | one stage or step, its log |

`BUILD` is a number or `lastBuild`, `lastFailedBuild`, `lastSuccessfulBuild` or
`lastCompletedBuild`. Not allowed on purpose: workspace files, artifacts, injected environment
variables, job configuration, the script console, and anything that changes something.
