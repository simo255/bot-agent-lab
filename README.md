# OpenBot Agent Lab

Twelve OpenBot agent profiles with their custom/local skill files and pinned references to external third-party dependencies. Each agent folder contains its full profile instructions and linked skill inventory.

## External dependencies (pinned, not vendored)

Third-party repositories are declared in [external.json](external.json) instead of copied into this repo:

| Dependency | Version | Pinned commit | License | Source |
|---|---|---|---|---|
| `muse-xkit` | 3.0.1 | `72602c6dbecf` | MIT | [Jonnyhlkw/muse-xkit](https://github.com/Jonnyhlkw/muse-xkit) |
| `pstack` (59 skills) | 0.15.46 | `792440e8a560` | MIT | [cursor/plugins/pstack](https://github.com/cursor/plugins/tree/792440e8a560a4a3f63748cdee70491ecd412982/pstack) |
| `openbot-*` (4 managed skills) | 0.95.0 | `9811c894a85d` | PolyForm Noncommercial 1.0.0 | [openbot-hub/openbot](https://github.com/openbot-hub/openbot/tree/9811c894a85d37e4a6293115c29d2fddbc7e1e3a/resources/managed-skills) |

- **muse-xkit** is fetched automatically at the pinned commit when you run `restore.py --with-muse-xkit` (requires `git`). For offline restores, pass `--muse-xkit-dir /path/to/muse-xkit`.
- **pstack** is published in the OpenBot Marketplace as `pstack` (which installs all 58 `pstack-*` skills with OpenBot adaptations) and is linked upstream in `external.json`.
- **openbot-charts**, **openbot-data**, **openbot-site-hosting** and **openbot-skill-creator** are OpenBot's own managed skills. They are not copied here. Get them from the OpenBot repository linked above.

## Restore from a checkout

Use Python 3.9+ on a UTF-8 system and choose a new output directory. To prepare just Loupe or the entire team, run from the repository root:

```sh
python3 restore.py --bot loupe --dest ./loupe-kit --verify --with-muse-xkit
python3 restore.py --all --dest ./team-kit --verify --with-muse-xkit
```

Share the resulting kit including hidden folders. The Muse launcher uses an absolute path, so run the command on the destination machine or update `scripts/avis` after moving the kit. Verification checks the original local skills before that path adjustment. Muse requires Linux tools including Bash, `timeout` and `/usr/bin/python3`.

## Activate manually

1. Create agents using `name`, `title` and `description` in each `profile.json`. Select the listed model if available. A `null` effort uses the host default. Match teammate names for delegation.
2. Install the contents of each `.agents/skills` folder using the destination's skill manager, keeping scripts and references together. Keep `.openbot/skills-disabled` separate. Install `pstack` from the OpenBot Marketplace (or upstream) for `dr eggbot v2`. Review `AGENTS.md` for Master.
3. Reconnect only the services needed using your own credentials. Listed MCP servers describe source access. Permissions and sessions do not transfer. X needs its browser extension for automatic input.
4. Test one read-only request per agent before scheduling anything. Configure personal alerts separately. Eggbot's two health checks should start paused.

This is a portable definition set. It does not recreate live accounts, chats, memories, personal routines, private documents, browser sessions, avatars or the host application.

## Licensing note

Original repository files (`README.md`, `restore.py`, `external.json`, `manifest.json`, agent profiles, and custom skills) are licensed under the [MIT License](LICENSE).

Some skills remaining in `skills_store/` carry a `NOTICE.txt` stating they are original instructions by the OpenBot team under **PolyForm Noncommercial 1.0.0** and keep their own `LICENSE.txt` and `NOTICE.txt`. External dependencies in [external.json](external.json) keep their upstream licenses (MIT for muse-xkit and pstack, PolyForm Noncommercial 1.0.0 for the OpenBot skills).

## Agents

- [Dotdot](agents/dotdot/README.md)
- [dr eggbot v2](agents/dr-eggbot-v2/README.md)
- [FlyHunter](agents/flyhunter/README.md)
- [Gemmy](agents/gemmy/README.md)
- [JobFather](agents/jobfather/README.md)
- [Loupe](agents/loupe/README.md)
- [Master](agents/master/README.md)
- [Meta](agents/meta/README.md)
- [Research Desk](agents/research-desk/README.md)
- [Shellsmith](agents/shellsmith/README.md)
- [Shopper](agents/shopper/README.md)
- [X](agents/x/README.md)
