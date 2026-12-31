# bilibili-skill

[![CI](https://github.com/styisme/bilibili-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/styisme/bilibili-skill/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/styisme/bilibili-skill)](https://github.com/styisme/bilibili-skill/releases)
[![License](https://img.shields.io/github/license/styisme/bilibili-skill)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue)](https://github.com/styisme/bilibili-skill)
[![Doubao%20Plugin](https://img.shields.io/badge/Doubao%20Plugin-install%20in%20one%20click-5B6BF0)](https://www.doubao.com/share-plugin/cgtf6h1wfclv7wumgjk733qknfo7zyd9)

[中文](README.md) · English

An unofficial bilibili CLI plus Agent Skill: query public data with one command, and read/write your own Creator Center. Current version **v0.11.0**.

> **For learning and testing only. Do not abuse.**
>
> - Not affiliated with bilibili. All endpoints are the ones the web client uses. Endpoint documentation comes from [inkn/bilibili-API](https://github.com/inkn/bilibili-API), a fork of `SocialSisterYi/bilibili-API-collect` (the original was shut down and its docs deleted on 2026-01-28), used under CC BY-NC 4.0.
> - Follow the site's terms and keep request rates low; do not use this for view farming, scraping private data, bulk actions on other accounts, or anything unlawful.
> - You are responsible for any account penalty, data loss or other consequence of using this project.
> - Redact `SESSDATA`, `bili_jct`, `accessKey` and `refresh` before posting logs, issues or screenshots.

## Features

- **331 subcommands**: 241 public/personal-data/PiliPlus commands (20 need login; includes 137 `pp-*` endpoint commands plus `pp-list`; writes are dry-run by default), 80 Creator Center (67 read / 13 write), 8 auth, 1 raw passthrough.
- **Only `requests`**: WBI signing, `buvid3` bootstrap and layered cookie loading are built in — no third-party signing library.
- **Multiple accounts**: `--cookie-file` selects both the source and the destination, so accounts never overwrite each other.
- **Safe writes**: every write command is dry-run by default (prints method / URL / params with `csrf` masked); add `--yes` to actually send.
- **Readable errors**: `-404 / -412 / -101 / -111 / 20082 / 20085 / 601 / 62003` are translated into a cause and a next step.
- **Single-video download**: `download` supports DASH/MP4, 1080P, ffmpeg merge, `--resume`, `--retry`, cover/metadata sidecars, and an explicit `--list` (max 20, no recursive crawling); authorized content only.
- **Batch and reports**: `batch` runs video/user/stats jobs from a text file; `creator-report` turns daily JSONL into Markdown or offline HTML with `--compare`; `transcript` merges subtitles, danmaku and top comments into a timestamped transcript; `subtitle`/`danmaku`/`comments` export with `--save`.
- **Full pagination**: `comments` `replies` `search` `fav` `user-videos` support `--all`, with page/item caps and a `truncated` flag.
- **Live monitoring**: `live-watch` diffs the previous live-state snapshot; `live-record` records a live stream for a short window under `--yes` (60s default, 300s cap).
- **Account profiles**: `login-import --as`, `login-list`, `login-use`, `login-remove`; files are 0600 and cookie values are never printed.
- **Ops**: `doctor` checks login, WBI, dependencies, ffmpeg, cache and server-time skew; `cache` inspects/clears the WBI cache; `completion` emits bash/zsh/fish scripts.
- **Agent friendly**: JSON on stdout, `--pretty`, `--raw`, and global `--format json|table|markdown`; URL allow-listing blocks non-bilibili and private-network hosts.

## Where the docs come from

Endpoint tables, parameters and error codes are compiled from the `docs/` of [inkn/bilibili-API](https://github.com/inkn/bilibili-API). It is a preserved fork of [SocialSisterYi/bilibili-API-collect](https://github.com/SocialSisterYi/bilibili-API-collect); the fork chain is `SocialSisterYi/bilibili-API-collect → Chilfish/bilibili-API → inkn/bilibili-API`.

- Original repo: on 2026-01-28 its maintainer received a lawyer's letter from bilibili's counsel alleging systematic collection and public distribution of non-public API documentation. It was shut down, all docs and source deleted, and now only shows a `# Deprecated` notice.
- The address this project actually references: <https://github.com/inkn/bilibili-API> (default branch `master`, `docs/` still readable).
- License: the fork still carries its `LICENSE`, **CC BY-NC 4.0** (no commercial use, attribution required). The parts of `references/` derived from it keep that restriction.
- This repository's own code (`scripts/bili.py`) is MIT; see [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
- The docs' warning still applies: do not abuse it, use it for learning and testing only, and treat struck-through endpoints as deprecated.

## Legal and usage risk

The original repo was closed not because its docs were inaccurate, but because **publishing non-public API documentation** was itself the complained-about act. `inkn/bilibili-API` merely preserves the deleted copy and grants no extra authorization; this project's `references/` is the same kind of content and carries the same kind of risk if published.

- Self-hosting or private study is comparatively low-risk; public forks, redistribution or commercial use need your own legal and ToS assessment first.
- If you only need a working CLI, keep `scripts/bili.py` and leave `references/` local instead of publishing it.
- Endpoints change; the docs are a snapshot. Account penalties, data loss and compliance risk from using this project are your own.

## Install

Python 3.9+.

Install it as a command (recommended; the console script is `bili`):

```bash
pip install "git+https://github.com/styisme/bilibili-skill.git"
bili --version
bili --help
```

For QR-code login rendered to a PNG, add the optional dependency:

```bash
pip install segno
```

Or run from a clone (when you are editing the code):

```bash
git clone https://github.com/styisme/bilibili-skill.git
cd bilibili-skill
pip install -r requirements.txt
python -X utf8 scripts/bili.py --version
```

To use it as an Agent Skill, place the directory under a skills root and rename it to `bilibili` so it matches the `name` in `SKILL.md`.

### Doubao plugin (one-click install, no environment setup)

The same capability is also packaged as a Doubao plugin. Open the link and confirm the install, then use it directly in a chat:

**https://www.doubao.com/share-plugin/cgtf6h1wfclv7wumgjk733qknfo7zyd9**

- After installing, pick "B站数据助手" under "技能·插件" below the input box in a new chat, or type `@` to find it (the business Skill name is `bilibili-data`; it ships the same `bili.py` and `references/`)
- Run `doctor` first. Dependencies are still `python3` + `requests`, plus `segno` for QR login and `ffmpeg` for download merging
- The plugin carries **no cookies**: login state is written only to `~/.bilibili-skill/cookie.txt` on your own machine via `login-import` or `login-qr`. Never paste cookies into a chat or a screenshot
- The plugin is updated by the author, so this link always points to the latest upload; inside the plugin, `login-import` defaults to your home directory rather than `scripts/` (the plugin package may be read-only)

How the plugin package maps to this repo (as of plugin v1.0.4, uploaded 2026-12-31):

| Item | Plugin v1.0.4 | Repo `main` |
| --- | --- | --- |
| `scripts/bili.py` | `0.11.0` | `0.11.0` |
| `SKILL.md` | plugin-adapted: `name: bilibili-data`, plus `metadata.display_name` / `icon`, two extra sections ("首次使用", "执行边界"), cookie paths moved to the home directory | `name: bilibili`, no `metadata` block |
| `references/` (`api-catalog` `auth` `creator` `endpoints` `fields` `piliplus` `upstream`) | identical to the repo | same |
| Default login-state location | `~/.bilibili-skill/cookie.txt` | `scripts/bili_cookie.txt` (override with `--cookie-file`) |
| Commands | 331 subcommands | 331 subcommands |
| `tests/`, `CHANGELOG.md`, `README` | not shipped | present |

The plugin is a **packaged snapshot**: code changes in the repo do not propagate automatically — re-upload the plugin and the link starts serving the new build. Conversely, editing the script inside the plugin directory only changes your local copy, not the repo.

## Quick start

```bash
# 1) Import a login session (PiliPlus JSON, browser cookie JSON, cookies.txt all work)
python -X utf8 scripts/bili.py login-import "account.json" --pretty
python -X utf8 scripts/bili.py login-status          # wait for is_login: true

# 2) Public data, no login needed
python -X utf8 scripts/bili.py video BV1xx411c7mD
python -X utf8 scripts/bili.py search "罗小黑战记" --type video
python -X utf8 scripts/bili.py bangumi ss1733

# 3) Your Creator Center
python -X utf8 scripts/bili.py creator-stat
python -X utf8 scripts/bili.py creator-archives

# 4) Writes: inspect the plan first, then add --yes
python -X utf8 scripts/bili.py creator-cover cover.jpg
python -X utf8 scripts/bili.py creator-season-create --title "Test season" --cover "<cover URL>" --yes
```

Second account:

```bash
python -X utf8 scripts/bili.py login-import "account.json" --mid <uid> --cookie-file scripts/bili_cookie_second.txt
python -X utf8 scripts/bili.py creator-stat --cookie-file scripts/bili_cookie_second.txt
```

## Command groups

| Group | Commands |
|---|---|
| Video | `video` `video-stats` `video-detail` `video-desc` `video-shot` `pages` `playurl` `download` `subtitle` `transcript` `tags` `related` `online` `chapters` `replies` `danmaku` `comment-count` |
| Search / rankings | `search` `search-all` `search-suggest` `search-default` `hot-search` `hot` `ranking` `weekly-list` `weekly-one` `precious` `recommend-feed` `rec-archives` |
| User / content | `user` `user-videos` `user-stat` `user-card` `user-articles` `user-audios` `following` `followers` `history` `toview` `fav` `fav-info` `fav-ids` `fav-folders` `series` `collection-videos` `dynamic` `article` `article-info` `article-list` `audio` `audio-lyric` |
| Bangumi / live | `bangumi` `bangumi-section` `bangumi-timeline` `bangumi-index` `live` `live-init` `live-master` `live-status` `live-playurl` `live-danmaku-history` `live-areas` `live-recommend` `live-watch` `live-record` |
| Utilities / full catalog | `batch` `doctor` `cache` `completion` `buvid` `server-time` `api` `api-list` |
| Creator · dashboard | `creator-stat` `creator-trend` `creator-article-trend` `creator-article-stat` `creator-compare` `creator-playsource` `creator-dist` `creator-survey` `creator-daily` `creator-report` |
| Creator · videos | `creator-archives` `creator-archive` `creator-rating` `creator-rating-history` |
| Creator · seasons | `creator-seasons` `creator-section` `creator-season-aid` `creator-season-create` `creator-season-edit` `creator-season-del` `creator-section-edit` `creator-episodes-add` `creator-season-switch` |
| Creator · upload helpers | `creator-templates` `creator-topics` `creator-topic-types` `creator-tag-check` `creator-desc-format` `creator-tids` |
| Creator · writes | `creator-cover` `creator-submit` `creator-edit` `creator-upload` `creator-del-article` `creator-del-dynamic` `creator-post` |
| Auth / passthrough | `login-import` `login-qr` `login-status` `login-clear` `login-list` `login-use` `login-remove` `raw` |

Run `<command> --help` for parameters. Endpoint and field details live in [`references/endpoints.md`](references/endpoints.md), [`references/fields.md`](references/fields.md) and [`references/creator.md`](references/creator.md).

### Download, batch and export

```bash
python -X utf8 scripts/bili.py download BV1xx411c7mD --out downloads
python -X utf8 scripts/bili.py download BV1xx411c7mD --qn 64 --dry-run
python -X utf8 scripts/bili.py download BV1xx411c7mD --resume --retry 3 --cover --metadata
python -X utf8 scripts/bili.py download --list ids.txt --dry-run
python -X utf8 scripts/bili.py batch ids.txt --task video --out result.jsonl --jsonl
python -X utf8 scripts/bili.py creator-report --days 30 --out report.md
python -X utf8 scripts/bili.py creator-report --days 7 --compare --html --out report.html
python -X utf8 scripts/bili.py transcript BV1xx411c7mD --limit 200 --save transcript.md
python -X utf8 scripts/bili.py subtitle BV1xx411c7mD --save subs.srt
python -X utf8 scripts/bili.py danmaku BV1xx411c7mD --save danmaku.ass
python -X utf8 scripts/bili.py comments BV1xx411c7mD --save comments.csv
```

`download` is single-video or explicit-list only: `--list` handles at most 20 user-supplied BV/av IDs and never crawls a UP, favorite folder or season recursively. It does not bypass paid/member/teen restrictions and caps at 1080P by default. Use it only for content you own or are authorized to archive; do not redistribute.

## Full endpoint catalog

`scripts/api_catalog.py` encodes all **477 endpoints (476 from the docs + 1 verified supplement)** (318 GET / 159 POST), so `api` / `api-list` can call them by slug without a hand-written wrapper:

```bash
python -X utf8 scripts/bili.py api-list --group 用户 --detail
python -X utf8 scripts/bili.py api x-space-top-arc --param vmid=37737161
python -X utf8 scripts/bili.py api x-dynamic-feed-dyn-thumb --param dyn_id=123          # POST dry-run
python -X utf8 scripts/bili.py api x-dynamic-feed-dyn-thumb --param dyn_id=123 --yes    # send
```

The full list is in [`references/api-catalog.md`](references/api-catalog.md); the 167 extra endpoints found in the PiliPlus client are in [`references/piliplus.md`](references/piliplus.md). Eight endpoints marked deprecated are listed but refused; POST endpoints are dry-run unless `--yes` is passed.

## Credentials

`SESSDATA`, `bili_jct`, `accessKey` and `refresh` are equivalent to your password.

- Sessions default to `scripts/bili_cookie.txt`, which is git-ignored. Never commit, screenshot or paste them into an issue.
- Error output masks `csrf`, but a dry-run URL can still contain other parameters — check before sharing logs.
- `login-clear` removes the saved session (combine with `--cookie-file` for a specific account).

## Verified / known limits

- All 21 Creator Center read endpoints were exercised; `creator-rating-history` is 404, `creator-playsource` returns `data: null`, `creator-topic-types` always returns 20003 — upstream issues, not client bugs.
- The full season write chain (create → edit → rename section → add episode → remove → delete) passed on an account with sufficient permissions, and the test data was cleaned up.
- Accounts without the season feature get `20082 "too many seasons"` from `season/add` even with zero seasons — it means the permission is not enabled.
- Repeated preupload from one IP triggers `406 + code 601` regardless of account: an IP/device-level cooldown.
- Chunked upload after `preupload` and the real `add/v3` submission are not yet verified end to end. Start with `creator-upload --probe --yes` to test the channel only.

## Layout

```
SKILL.md                 # Agent entry point: when to use, how to call, pitfalls
scripts/bili.py          # the only executable, 331 subcommands
references/
  auth.md                # login: import / QR / credential rules
  endpoints.md           # public + Creator Center endpoint tables
  fields.md              # common response fields
  creator.md             # Creator Center details and write-test findings
  upstream.md            # upstream doc sources and trade-offs
  piliplus.md            # every endpoint found in the PiliPlus client (30 hand-written + 137 pp-*)
```

## AI involvement and guidelines

This project follows [styisme/ai-development-guidelines](https://github.com/styisme/ai-development-guidelines) (v1.0.0, CC BY 4.0): humans own requirements, review, verification and release decisions; AI generates, and generated work must be verifiable and disclosed.

- [AI_DISCLOSURE.md](AI_DISCLOSURE.md) — what AI produced, what humans did, verification status and known risks (about 95% of the code is AI-generated)
- [docs/AI-DEVELOPMENT-GUIDELINES.md](docs/AI-DEVELOPMENT-GUIDELINES.md) — the full guideline (Chinese translation of upstream v1.0.0)
- [.github/pull_request_template.md](.github/pull_request_template.md) — PR checks: AI involvement, build on target, human review of sensitive code

## Development and release

The version lives in exactly two places: the top of `CHANGELOG.md` and `VERSION` in `scripts/bili.py`; CI fails if they disagree.

- `ci.yml` runs on every push and PR: version check, `py_compile`, `--version`, `--help`, subcommand count (330), `SKILL.md` frontmatter, and a check that no session files are tracked. It also runs offline unit tests on Python 3.9–3.13 plus Windows 3.12, and verifies `pip install .` exposes a working `bili` command. It never calls bilibili.
- `release.yml` runs only when `CHANGELOG.md` changes or on manual dispatch. It reads the first version heading, skips if a release with that tag already exists, otherwise zips the whitelist of files into `bilibili-skill-<version>.zip`, extracts the matching CHANGELOG section as release notes, and creates the Release.

Before committing:

```bash
python -X utf8 -m unittest discover -s tests -v
python -X utf8 -m py_compile scripts/bili.py
python -X utf8 scripts/bili.py --version
python -X utf8 scripts/bili.py --help
```

See [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) and [CONTRIBUTING.md](CONTRIBUTING.md) for details.

## Related docs

- [CHANGELOG.md](CHANGELOG.md) — release history and the single source of the version used by CI
- [CONTRIBUTING.md](CONTRIBUTING.md) — environment, layout, validation and commit rules
- [AI_DISCLOSURE.md](AI_DISCLOSURE.md) — AI involvement and verification status
- [docs/AI-DEVELOPMENT-GUIDELINES.md](docs/AI-DEVELOPMENT-GUIDELINES.md) — AI development guideline (upstream v1.0.0)
- [SECURITY.md](SECURITY.md) — credential handling and private reporting
- [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) — upstream docs, dependencies and trademark attribution
- [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) — validation levels, CI constraints and release flow
- [references/](references/) — endpoint tables, fields, auth details and Creator Center findings

## License and sources

- This repository's own code (`scripts/bili.py`, workflows) is [MIT](LICENSE).
- Documentation content in `references/` comes from [inkn/bilibili-API](https://github.com/inkn/bilibili-API), a preserved fork of `SocialSisterYi/bilibili-API-collect` (the original is shut down and deleted).
- The fork's `LICENSE` is **CC BY-NC 4.0** (no commercial use, attribution required); `references/` keeps that restriction.
- Full details in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

Not an official bilibili project and not affiliated with bilibili. **The API documentation derived from the fork is for learning and testing only, with no commercial use**; the code is MIT. Endpoints may break when the site changes, and you use it at your own risk.
