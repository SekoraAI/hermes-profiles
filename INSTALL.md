# Installing the profiles into a Hermes instance

This guide lists what each profile adds to a Hermes instance and gives the commands to add all of them, or a chosen few. It covers a native install (`~/.hermes`) and a Docker deployment (state under `/opt/data`).

There is no installer script yet. The steps below are the manual procedure that a script would automate.

**Tested with:** Hermes Agent v0.23.6 on macOS (native install), on 2026-12-04. Steps 1 to 4, Update and Remove were run as written, in `zsh`, for two profiles (`ceo` and `technical-architect`), which were then removed. The loop has not been run for all 42 profiles, and the Docker steps have not been run from this guide.

## What each profile adds to the instance

Hermes keeps one directory per profile: `~/.hermes/profiles/<name>/` on a native install, `/opt/data/profiles/<name>/` in the Docker image. Installing a profile from this repo means creating that directory with Hermes and then adding three things from `profiles/<name>/`:

| From this repo | Goes to | What Hermes does with it |
|---|---|---|
| `SOUL.md` | `<profile dir>/SOUL.md` | Loads it as the profile's identity at the start of every session. |
| `skills/` (every entry) | `<profile dir>/skills/` | Lists each skill for the agent, which loads one with `skill_view('<skill>')`. A category directory such as `architecture/` is copied whole. |
| `profile.yaml` | `<profile dir>/profile.yaml` | Reads `description`, which the Kanban decomposer uses to route tasks by role. Hermes ignores the `skills:` and `org:` blocks. |

For all 42 profiles this is 42 profile directories and 119 skill directories, about 12 MB.

`hermes profile create` adds the rest of the directory itself: an empty `.env`, the session database, and folders for memories, sessions, logs and cron jobs.

## What is not installed

These files in `profiles/<name>/` are for people and for coding agents working in this repo. Hermes does not read them from a profile directory, so the steps below do not copy them:

- `README.md`
- `AGENTS.md` and `CLAUDE.md`. Hermes loads `AGENTS.md` from the directory a session runs in, not from the profile directory.
- `bin/hermes-profile-wrapper.sh` (the nine executive profiles only), a helper for Paperclip adapters.
- `ORG-CHART.md` at the repo root.

Two consequences:

- The **Loading Order** and **Trigger Patterns** in a profile's `AGENTS.md` do not reach the installed agent. It still sees its skills by name and description, and each `SOUL.md` states the output contract.
- The **Org Position** section (who the profile reports to and works with) does not reach the installed agent either. Whether to carry that into the instance is an open question; see [Open questions](#open-questions).

## What the instance must supply

The profiles carry no model settings, credentials or tool configuration. Each installed profile needs:

- **A model.** A new profile has no model until you set one. The install step below sets the same provider and model on every profile.
- **A login or API key for that model.** With `--no-credentials`, a new profile holds no keys of its own and uses the default profile's logins for any provider it has not signed in to. If the default profile is signed in to the provider you choose, no further step is needed.

Optional, and not covered by this guide:

- A gateway API key per profile, if another system (for example Paperclip) calls the profile through the gateway. Follow the deployment's own profile setup guide.
- A memory provider and bank per profile.
- Tool permissions, MCP servers and connectors per profile. A new profile starts with the Hermes defaults.

Nothing in the profiles or their skills requires an environment variable.

## Before you start

1. **Check the Hermes version.** Run `hermes --version`. These steps use `hermes profile create --no-credentials`, which older versions may not have; check with `hermes profile create --help`.
2. **Decide which profiles to install.** All 42 is the default. A running multiplexed gateway starts serving every new profile as soon as it is created.
3. **Back up the instance** if it already has profiles you care about.
4. **Get this repo onto the machine** that runs Hermes. For Docker, see [Docker: get the repo into the container](#docker-get-the-repo-into-the-container) first.

## Step 1: Settings

Run every block in this guide in the same shell session, as the user that owns the Hermes data. The blocks use only POSIX shell syntax; they were tested in `zsh`.

```sh
# Where this repo is checked out
SRC="$HOME/hermes-profiles"

# Where Hermes keeps profiles: ~/.hermes/profiles (native) or /opt/data/profiles (Docker)
PROFILES_HOME="$HOME/.hermes/profiles"

# Model for every installed profile. Leave both empty to set models yourself later.
PROVIDER="anthropic"
MODEL="claude-fable-5-2"

# Profiles to install, separated by spaces. Leave empty to install all of them.
ONLY=""
```

Set `PROVIDER` and `MODEL` to a provider and model that the instance's default profile can already use.

## Step 2: Check for names already in use

```sh
for dir in "$SRC"/profiles/*/; do
  name=$(basename "$dir")
  if [ -n "$ONLY" ]; then case " $ONLY " in *" $name "*) ;; *) continue ;; esac; fi
  [ -e "$PROFILES_HOME/$name" ] && echo "already exists: $name"
done
hermes profile list
```

The install step skips every name this prints and leaves that profile untouched. If an existing profile should be replaced by the one from this repo, decide that per profile: either remove it first (see [Remove](#remove)) or bring it up to date with the [Update](#update) step, which overwrites its `SOUL.md` and the skills that come from this repo.

## Step 3: Install

```sh
for dir in "$SRC"/profiles/*/; do
  name=$(basename "$dir")
  if [ -n "$ONLY" ]; then case " $ONLY " in *" $name "*) ;; *) continue ;; esac; fi
  dest="$PROFILES_HOME/$name"
  if [ -e "$dest" ]; then echo "skipped (already exists): $name"; continue; fi

  if ! hermes profile create "$name" --no-credentials --no-skills --no-alias </dev/null >/dev/null; then
    echo "FAILED to create: $name"; continue
  fi
  cp "$dir/SOUL.md" "$dest/SOUL.md"
  cp "$dir/profile.yaml" "$dest/profile.yaml"
  cp -R "$dir/skills/." "$dest/skills/"
  if [ -n "$PROVIDER" ] && [ -n "$MODEL" ]; then
    hermes -p "$name" config set model.provider "$PROVIDER" </dev/null >/dev/null
    hermes -p "$name" config set model.default "$MODEL" </dev/null >/dev/null
  fi
  echo "installed: $name"
done
```

What the three flags do:

- `--no-credentials`: without it, Hermes copies the default profile's `.env` (every API key in it) and its model settings into each new profile. With it, the profile gets an empty `.env` and still uses the default profile's logins.
- `--no-skills`: without it, Hermes seeds its full set of bundled skills into the profile. With it, the profile has only the skills from this repo plus the built-in `hermes-agent` skill, and Hermes updates do not add more.
- `--no-alias`: without it, Hermes creates a shell command named after each profile.

The step is safe to run again: it skips every profile that already exists.

## Step 4: Verify

```sh
hermes profile list

for dir in "$SRC"/profiles/*/; do
  name=$(basename "$dir")
  if [ -n "$ONLY" ]; then case " $ONLY " in *" $name "*) ;; *) continue ;; esac; fi
  dest="$PROFILES_HOME/$name"
  cmp -s "$dir/SOUL.md" "$dest/SOUL.md" || echo "SOUL.md differs or is missing: $name"
  for skill in "$dir"/skills/*/; do
    diff -rq "$skill" "$dest/skills/$(basename "$skill")" >/dev/null 2>&1 || echo "skill differs or is missing: $name/$(basename "$skill")"
  done
done
echo "file check finished"
```

Expected: `hermes profile list` shows each installed profile with the model you set, and the loop prints only `file check finished`.

Then check one profile end to end. Run this from a directory that is not a git checkout, so no project `AGENTS.md` is loaded:

```sh
hermes -p ceo skills list
hermes -p ceo chat -q "In one line, what is your role? Then list the skills you can load."
```

Expected: the skills list shows the profile's skills from this repo plus `hermes-agent`, and the reply describes the profile's role. A reply of "Hermes is not connected to any AI provider yet" means the profile has no model or the default profile has no login for that provider; see [What the instance must supply](#what-the-instance-must-supply).

## Docker: get the repo into the container

Do this before Step 1, then run Steps 1 to 4 inside the container. These commands are assembled from the deployment notes and have not been run from this guide; check the container name and paths against your deployment first.

1. On the Docker host, clone or update this repo.
2. Copy it into the Hermes volume and hand it to the `hermes` user. Replace `hermes-container` with the name of your container:

   ```
   docker exec -u hermes hermes-container mkdir -p /opt/data/src/hermes-profiles
   COPYFILE_DISABLE=1 tar -C /path/to/hermes-profiles --exclude=.git -cf - . | docker exec -i -u hermes hermes-container tar -x -C /opt/data/src/hermes-profiles
   ```

3. Open a shell in the container as the `hermes` user, never as root. Files written as root make the gateway fail on files it cannot read or write:

   ```
   docker exec -it -u hermes hermes-container sh
   ```

4. In that shell, use these settings in Step 1:

   ```
   SRC="/opt/data/src/hermes-profiles"
   PROFILES_HOME="/opt/data/profiles"
   ```

Do not mount a host SSH key or pass a git token into the container to clone there; every profile's terminal could read it.

## Update

After this repo changes, pull it (and copy it into the container again for Docker), run the Step 1 settings, then:

```sh
for dir in "$SRC"/profiles/*/; do
  name=$(basename "$dir")
  if [ -n "$ONLY" ]; then case " $ONLY " in *" $name "*) ;; *) continue ;; esac; fi
  dest="$PROFILES_HOME/$name"
  if [ ! -d "$dest" ]; then echo "not installed: $name"; continue; fi
  cp "$dir/SOUL.md" "$dest/SOUL.md"
  for skill in "$dir"/skills/*/; do
    entry=$(basename "$skill")
    rm -rf "$dest/skills/$entry"
    cp -R "$skill" "$dest/skills/$entry"
  done
  echo "updated: $name"
done
```

- This overwrites `SOUL.md` and each skill that comes from this repo. Edits made to those files on the instance are lost; make changes in this repo instead.
- It leaves everything else alone: model settings, `.env`, memories, sessions, and skills that did not come from this repo.
- It does not copy `profile.yaml` again, because Hermes stores its own data in that file after install (for example a display name). If a description changed, set it with `hermes profile describe <name> --text "<new description>"`.
- It does not remove a skill that a profile no longer bundles. Delete `<profile dir>/skills/<skill>` by hand.
- A profile added to the repo since the last install shows as `not installed`; run Step 3 to add it.

Run Step 4 afterwards.

## Remove

```
hermes profile delete -y <name>
```

This deletes the profile directory, including its memories and sessions. Hermes stops that profile's gateway connection first.

## Open questions

- **Org chart and loading order.** Nothing installed tells a profile who it reports to, who it works with, or the order to load its skills in. Options are to add that text to each `SOUL.md`, or to generate it into a skill each profile bundles.
- **Installer script.** The loops above could become `scripts/install_profiles.sh` with the same settings as options.
- **Profile distributions.** Hermes can install and update a profile with `hermes profile install <directory>` when the directory has a `distribution.yaml`. Adding one per profile would replace the copy steps and give `hermes profile update`, but that install does not copy `profile.yaml` (so no description), and it seeds bundled skills unless the profile is set to opt out.
- **Docker steps** need a run against a real deployment before they are relied on.
