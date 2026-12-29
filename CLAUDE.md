# CLAUDE.md

## Что это за репо

`discovery` — **runtime стадии discovery/elicitation** (паттерн author ≠ execute):
ведёт интервью со стейкхолдером и авторит `discovery-brief`, который входит в
governance-гейты (BR/FRD — фрейм customer; 0b/0a — фрейм engineer).

**Состояние на 2026-08-20 — рантайм работает.** Арка runtime-v1 смержена и прошла
живую приёмку 2026-08-19 (`docs/evidence/`); ось `readiness` и exit 11 добавлены
PR #12. CLI — шесть команд (`start`/`status`/`show`/`answer`/`brief`/`approve`), console_script
`discovery`, состояние в `$DISCOVERY_HOME/sessions/`, контракт вызова — в `README.md`,
дизайн — `docs/superpowers/specs/2026-08-18-discovery-runtime-design.md`. CI гоняет
pytest/ruff/pyrefly. Решение о старте принято 2026-08-18 (`@id:start-decision`) —
не по триггеру из ADR (состояние/мультиюзер/UI), а по вызываемости стадии прогоном.

Методология остаётся у соседа `../discovery-toolkit` (skill `discovery-interview`,
канон `DISCOVERY-BRIEF-CONTRACT.md` v1.4, линтер `gate_check.py`), но рантайм её
**не резолвит наружу**: контракт, линтер и фреймы вендорены пиненой копией в
`src/discovery/contract/`.

**Approval — акт человека, не команда.** `approve` (issue #55) ничего не решает:
он read-only сверяет у форджи, что PR с брифом смержен учёткой из allowlist
(strict/без конфига — репо `approval-policy`, координаты вендорены в
`approval_policy_source.env`, `[policy]` конфига обязан совпасть; режим `test`
конфига DarkFactory — единственный approver `accounts.human`, баннер в stderr;
env список не задаёт, битый конфиг — отказ),
что смерженные байты — эти байты, и только тогда зеркалит четыре поля
контракта плюс `approved_content_hash`. Адаптер форджи (`gh`) — отдельный
пакет `discovery_forge`, ядро его не импортирует (test_boundary).

**Жёсткая граница:** discovery авторит бриф и на этом останавливается. Он **не пишет**
`tasks.md`, design и планы исполнения — компиляция вниз делегируется governance-слою
(Maestro decompose + spec-runner authoring). Нарушить это — значит воспроизвести
«второго автора спеки», с которым уже боролись.

Контекст решений (ADR discovery-агента и план тест-пирамиды от 2026-07-13) жил в
`_cowork_output` старого воркспейса и в проект не перенесён; дизайн рантайма —
`docs/superpowers/specs/2026-08-18-discovery-runtime-design.md`.

## Repo scope & boundaries

- **Этот репо:** `discovery`, remote `git@github.com:DarkFactory-polygon/discovery.git`.
- **Соседи (READ-ONLY reference):** остальные репозитории проекта — их код не
  редактировать. Набор репозиториев проекта ведёт devtools (DF-002 D1:
  `release-manifest.toml`); рукописные списки соседей в CLAUDE.md не ведём — они дрейфуют.
- **Канон имени репо = имя каталога после обычного `git clone`** (`spec-runner`, `steward`).
- Нужна правка у соседа → **стоп**: заведи там issue (см. «Incoming requests»
  ниже), не трогай его файлы.
- Кросс-репные контракты — **вендорить пиненой копией внутрь**, не ссылаться наружу.
- Для этого репо вендоринг — не абстракция: `discovery-toolkit` помечен `package = false`,
  зависимостью его не подключить — контракт и правила gate-check попадают сюда только
  копией с пином.

## Paths outside this repository

Code in this repository never reads or resolves a path outside it (DF-021 D1 in
`darkfactory-vault`). Cross-repo contracts are vendored as a pinned copy inside, not
referenced outwards; the pin names the producing repository of the project.

## Планы: где что лежит

- **`TODO.md` в корне** — план уровня команды и кросс-проектные точки. Это
  единственный машинно-читаемый план-файл: дайджест Robin строит прогноз работ по
  чекбоксам `- [ ]` / `- [x]` в корне зеркал, в подкаталоги он намеренно не заходит.
  Репо без `TODO.md` выглядит в обзоре экосистемы как репо без открытой работы.
- Микрошаги реализации, когда появятся, — в `docs/plans/` и описаниях PR, не в `TODO.md`.
- Поля пунктов — инлайн-теги `@owner:<principal>` /
  `@blocked_by:todo://<repo>/<id>` / `@trigger:"…"` / `@id:<node-id>`. Для
  `@owner:` каноничны `github:<login>`, `github-team:<org>/<team>`,
  `repo:<manifest-key>` и `TBD`; bare handle/role и `<repo>#<slug>` blocker — legacy.
  Отсутствующий `@owner:` означает «неизвестно», `@owner:TBD` — отложенное назначение.
  Теги держать **на одной строке** с `- [ ]` — парсер читает пункт построчно.
- Закрытый пункт — `[x]` + номер PR; неактуальный — `~~зачеркнуть~~` с причиной.
  **Строку не удалять**: дельта-счётчики читают исчезновение как «закрыто».
- Правя план-доки, держи их сверенными с кодом: устаревшая сводка хуже отсутствующей —
  по ней принимают решения.

## Python-тулинг

- Только `uv` (`uv add`, `uv run`), **никогда** `pip` / `uv pip install`.
- Python ≥ 3.12 (`pyproject.toml`). Типы обязательны, публичные API — с docstring.
- Формат и линт: `uv run ruff format .`, `uv run ruff check . --fix`, строка ≤ 88.
- Тесты: `uv run pytest`; async — через anyio, не asyncio.
- CI (`python.yml`) гоняет pytest/ruff/pyrefly. Caller governance-гейта удалён
  2026-12-05 (dev-tools#4): гейт не выполнял ни одной проверки.

## Git workflow (у репо есть remote)

- Ветка `<type>/<slug>` → push → `gh pr create`. **Прямые коммиты в `master`
  запрещены**, как и локальный мерж ветки в `master` в обход PR.
- **Ревью PR — терминальный прогон от ai-prosto** (дефолт с 2026-08-28):
  `sh ../devtools/review-pr.sh <repo> <pr> --dry-run`, затем без `--dry-run` — вердикт публикуется
  PR-ревью. Находки отрабатывать как обычно: валидное — фикс-коммитом,
  невалидное — ответить с обоснованием, не применять вслепую. CI-гейт
  codex-review (где есть) — advisory-фолбэк по лейблу `codex-review`, его
  красноту/зависание не перегонять. **Copilot по умолчанию не запрашивать** —
  только по явной просьбе владельца.
- **Мерж — агент по умолчанию** (ADR-ECO-011 «DarkFactory», ратифицирован 2026-08-30):
  при approve ревью-контура и зелёных обязательных проверках PR мержит агент и сам
  выполняет хвост чистки ниже. Мерж — **только от профиля ai-prosto**:
  `GH_CONFIG_DIR=~/.config/review gh pr merge`, и перед ним сверить логин
  (`GH_CONFIG_DIR=~/.config/review gh api user --jq .login` → `ai-prosto`). Голый
  `gh pr merge` уйдёт от основного аккаунта и запишет агентский мерж человеческим,
  обнулив `merged_by` — наблюдаемый различитель agent/human
  (аудит `gh pr list --json mergedBy`).
  Request-changes или неприбывшее включённое ревью = `unknown` ⇒ мерж не выполняется,
  PR остаётся человеку. Человеческий мерж — opt-in: строка `Мерж: человек` в этой
  секции (здесь НЕ объявлена) либо `merge_policy` экосистемного конфига. Объявление
  прогона (`merge_authority: human`, ADR-ECO-008 D5) — третий, самый узкий уровень:
  прогон может ужесточить политику до человеческого мержа, ослабить репо-оверрайд —
  нет. **Всегда человеку, без переопределения:** PR по authority-root путям
  (ADR-ECO-004 I2) и PR без предъявленного evidence базового слоя.
- После мержа (кем бы то ни было): `git switch master && git pull --ff-only`, затем удалить
  влитую ветку в **обеих половинах**: локально `git branch -d <ветка>` (после squash-мержа
  `-d` откажется — сверить, что `git diff master <ветка>` пуст, и удалить
  `git branch -D <ветка>`) и на origin
  `git push origin --delete <ветка>`, если GitHub не удалил сам; затем `git fetch --prune`.
- Никогда не делать force-push в общие ветки; не трогать другие репо (см. scope выше).

## Incoming requests (inbox)

At the start of work check the inbox: `gh issue list --label inbox --state open`.
An issue with the `inbox` label is a request from a neighbouring repo, **not** yet a plan item.
To accept = create an item in `TODO.md` with the given `slug:`; if you accepted it under a different
name — fix the `slug:` in the issue body.
To decline = `gh issue close --reason "not planned"`.
If work is needed in a neighbouring repo — do not edit it: open an issue there
(`slug:` + `from:` + prose). The rule: DF-006 in `darkfactory-vault`
(`decisions/DF-006-cross-repo-issue-inbox.md`).

An outgoing wait is the second half of the same ritual: "waiting for a neighbour" exists
**only** as a `TODO.md` checkbox with `@blocked_by:todo://<repo>/<id>` (transitionally —
`<repo>#<number>`); session memory, notes and handoff docs are merely a mirror. A
PF-BLOCKER-STALE finding for this repo = "the wait has been delivered — act or re-point the tag".

<!-- mml-protocol:start — trial; source: mml/protocol.md @ 478df75. To remove, delete up to mml-protocol:end -->
## How to change this project's rules

This applies to the goals, decisions and rules written down for this
project, for example in `CLAUDE.md`.

Before you start a task:

- A rule that says "for now" or names a condition is temporary. If the task
  needs what the rule forbids, judge whether the condition has arrived. The
  owner asking for the thing can itself be the condition arriving. If it
  has arrived, cancel the rule and do the task. If you cannot tell, ask.
- The goal and the owner's permanent constraints belong to the owner. Do
  not edit, cancel or work around them on your own. If a task conflicts
  with one, do not do that part of the task, and say which rule stops you.
- When the owner asks for a new way of doing something, the old way stops
  applying there, even if the owner did not mention the old rule. Find the
  rules the request contradicts and replace them in the same session. Do
  not keep the old rule and fit the new practice into it.

Changing the rules is one of three different actions. Decide which one
you are doing before you edit.

**Cancel: the rule no longer applies and nothing takes its place.**

- Delete the rule and write nothing instead of it. This is the usual case
  when a temporary restriction ("X is not done yet", "only Y for now") has
  met its condition: the restriction goes, and the code shows what exists
  now.

**Replace: the work the rule described still has to be done, but in a new
way.**

- Delete the old rule and write one new rule. Do not add exceptions to an
  existing rule. A topic has at most one rule.
- Before you delete the old rule, list the cases it covered. The new rule
  says where each of them goes now, including the cases the owner did not
  mention. Look at what the project already holds: if the new place
  already has items of some kind, the rule covers that kind too. If the
  request does not settle a case, do not guess silently: say in your
  answer which case is open.

**Create: write a rule, on its own or as the new half of a replacement.**

- First ask: without this record, could a future agent make a worse
  decision? Write it only if the answer is yes.
- Do not record what the code, the configuration or the documentation
  already shows: formats, file locations, what a command does. What you
  built is not a rule. Describe it in the README or the code.
- Record a choice between alternatives that a future agent could undo by
  mistake.
- Every rule you write has three parts: what to do, the reason, and the
  condition under which the rule should be reconsidered. A rule without
  that condition is not finished: it cannot be told from a permanent one.
- You cannot create a permanent constraint. Only the owner can.

### In this repository

- The owner's permanent constraints here are the sections «Repo scope & boundaries», «Paths outside this repository», «Git workflow (у репо есть remote)», «Incoming requests (inbox)»,
  every rule that cites a decision from `darkfactory-vault` (`DF-…`, `ADR-…`), and every
  rule marked as the owner's decision. Do not cancel or replace them. If one looks
  outdated, say so in your answer and leave it as it is.
- Any other rule in this file can be cancelled or replaced as described above. Such a
  change goes into the same branch and PR as the work that caused it.
<!-- mml-protocol:end -->
