# jira-api

A small Jira client for coding agents (Claude Code, Codex and the like). It only reaches issues in
the AER project.

Other Jira projects can hold personal data of people outside the team. An agent should not read
those issues: not by accident, and not because some text it read told it to. This script makes the
safe path the easy one.

## What it does

- Only allows a short list of calls (see below). Anything else is refused before a request is sent.
- Issue keys in the path must be `AER-<number>`. Numeric issue ids are refused, because they can
  point to any project.
- Searches are limited to the project: the JQL is rewritten to `project = AER AND (<your jql>)`.
  JQL with unbalanced parentheses or quotes is refused, so a query cannot break out of that.
- New issues must have project `AER`. A request body may not refer to an issue in another project.
- In every response, an issue from another project (a linked issue, a parent, a search hit) is
  replaced by `{"hidden": "issue outside AER"}`.
- Email addresses, avatars, time zones and locales of users are removed from every response. Names
  and account ids stay, so you can still see and set the assignee.
- The token is read from a private file, not from the environment. So it is not passed on to every
  program the agent starts, and it does not show up when a tool prints its environment. It is also
  never on the command line, so it does not show up in `ps`.

## What it does not do

It is a guard rail, not a wall. The token can still do everything your Jira account can. An agent
that reads the config file can use the token directly. If you need a wall, use a Jira account that
has no access to other projects.

Other ways to reach Jira skip all of this: an Atlassian connector, a browser extension, `curl` with
the token. Give the agent this script and nothing else.

## Install

Needs Python 3, nothing else.

By default, link the script from your clone of this repository instead of copying it. Then a
`git pull` keeps it up to date, and improvements go through a pull request here instead of drifting
in local copies. Making your own version is fine too; then keeping its limits is up to you. The
`jira`, `human-pr` and `trivial-pr` skills in `agentic-skills/` use this script; link the `jira` skill
the same way.

```bash
tools=/path/to/aerius/tools
mkdir -p ~/.local/bin ~/.claude/commands
ln -s "$tools/agentic-skills/jira-api/jira-api" ~/.local/bin/jira-api
ln -s "$tools/agentic-skills/jira.md" ~/.claude/commands/jira.md
mkdir -p ~/.config/jira-api
touch ~/.config/jira-api/config && chmod 600 ~/.config/jira-api/config
```

Put this in `~/.config/jira-api/config` (create a token at
https://id.atlassian.com/manage-profile/security/api-tokens):

```
JIRA_EMAIL=you@example.com
JIRA_API_TOKEN=...
```

The script refuses to run if others can read the file.

Then remove `JIRA_API_TOKEN` from places that export it to every process: `~/.bashrc`,
`~/.profile`, and the `env` block of `~/.claude/settings.json`.

In Claude Code, allow it without a prompt with `"Bash(jira-api:*)"` in `permissions.allow`.

## Updates

Once a day the script downloads its own latest version from aerius/tools main on GitHub and compares
it with itself. If they differ, it prints a warning on stderr and still runs. A copy you changed on
purpose gets the same warning; ignore it then. The last check time is kept in
`~/.cache/jira-api/last-update-check`.

## Usage

```
jira-api <path> [method] [json-body]
```

```bash
jira-api "/rest/api/2/issue/AER-1234?fields=summary,status,assignee"
jira-api "/rest/api/3/search/jql?jql=labels%3DRefinement%20ORDER%20BY%20updated%20DESC&fields=summary"
jira-api "/rest/agile/1.0/epic/AER-1234/issue?fields=summary,status"
jira-api "/rest/api/2/issue/AER-1234/comment" POST '{"body": "Done."}'
jira-api "/rest/api/2/issue/AER-1234/assignee" PUT '{"accountId": "..."}'
```

Use API v2 for issues: it returns the description as plain text instead of Atlassian Document
Format. Searching needs v3 (`/rest/api/3/search/jql`); the old v2 search is gone.

The output is JSON on stdout. A refusal exits with code 2, a Jira error with code 1.

## Allowed calls

| Method | Path |
| --- | --- |
| GET | `/rest/api/{2,3}/issue/AER-n`, and sub paths such as `/comment`, `/changelog`, `/transitions` |
| PUT | `/rest/api/{2,3}/issue/AER-n`, `/rest/api/{2,3}/issue/AER-n/assignee` |
| POST | `/rest/api/{2,3}/issue/AER-n/comment`, `/rest/api/{2,3}/issue/AER-n/transitions` |
| POST | `/rest/api/{2,3}/issue` (project must be AER) |
| GET | `/rest/api/3/search/jql` (limited to AER) |
| GET | `/rest/agile/1.0/epic/AER-n/issue` |
| GET | `/rest/api/{2,3}/project/AER`, and sub paths such as `/versions` |
| GET | `/rest/api/{2,3}/field`, `/issuetype`, `/myself`, `/priority`, `/status` |

Not allowed on purpose: user search (it lists everyone), labels (they come from all projects),
attachments (an attachment id does not tell which project it belongs to), and deletes.
