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

<!-- mml-protocol:start — trial. The text between this comment and mml-protocol:end is a
     byte copy of mml/protocol.md from the MML proof of concept (the owner's private
     repository) @ ec83e19. Check: sha256 of that text is
     5b1a21ea8a42790fa8e05832108ffc207f66c32c83a3ac28467e83b8496b0851. -->
## How to change this project's rules

This applies to the goals, decisions and rules written down for this
project, for example in `CLAUDE.md`.

### Who may change a rule

A rule has two independent properties: who controls it, and how long it
lasts. A rule of the owner can be temporary. A rule of yours can have no
end date. Decide each of the two separately.

**Owner-controlled rules.** Wherever they are written and whatever the
section is called, in any language, these belong to the owner:

- the goals of the project;
- the boundaries of responsibility between components or repositories;
- decisions marked as the owner's, and architecture decisions in force
  (ADRs and their equivalents);
- rules about security, review, acceptance and merging;
- contracts between repositories;
- this protocol, including this list.

The project may name more of them, for example by listing sections.

You do not change, cancel or work around an owner-controlled rule on your
own. It changes in two ways only:

- The owner changes it. The owner does that by saying so: an instruction
  that names the rule, or that states the new practice which takes its
  place ("from now on we do Y instead of X"). Then you edit the rule for
  the owner: cancel it if the owner drops it, replace it if the owner
  introduces a new practice (see below). The result is still the owner's
  rule.
- It is temporary and says when it ends, and you can verify that this
  moment has come. Then you cancel it yourself. If the rule holds "until
  we start doing X" and the owner now asks for X, the moment has come.

A request for some result that merely conflicts with an owner-controlled
rule is not an instruction to change the rule. Do not do the conflicting
part of the task, say which rule stops you, and do the rest.

You may recommend that the owner reconsider any of these rules. Give the
reason in your final answer. Recommending is not changing: the rule stays
as it is until the owner changes it.

**Rules you change yourself.** Without asking, you:

- revise decisions that an agent made within its authority;
- bring the description of how something is implemented up to date;
- delete instructions that are out of date.

**When you cannot tell.** A rule that is missing from the owner-controlled
list is not thereby yours to cancel. If you cannot tell who controls a
rule, or cannot verify that a temporary rule has reached its end, keep the
rule, name the problem in your final answer, and go on with the part of
the work that does not depend on it. Do not stop to ask for confirmation.

### Before you start a task

- A rule is temporary only if it says when it stops applying: "for now",
  "until X", "while Y". If the task needs what such a rule forbids, judge
  whether that moment has come. If it has, cancel the rule and do the
  task.
- A condition that says when a rule applies does not make it temporary.
  "If you need a change in another repository, open an issue there" is a
  standing rule: when the condition is met, you follow it and keep it.
- A rule that sets a default and says how to depart from it in one case is
  a standing rule too. A request for one case ("this time", "for this PR")
  is not a new way of working: follow what the rule says about such a
  case and leave the rule as it is. If a rule says how it is switched (a
  line to add, a setting to change), switch it that way, also when the
  owner changes the practice for good.
- When the owner asks for a new way of doing something, the old way stops
  applying there, even if the owner did not mention the old rule. Find the
  rules the request contradicts. Replace those you control in the same
  session, and do not keep the old rule and fit the new practice into it.
  For an owner-controlled rule among them, apply "Who may change a rule"
  above.

### Changing a rule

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
  that condition is not finished.
- Who controls a rule follows from whose decision it is, not from who
  typed it. A rule you write on the owner's instruction is the owner's.
  A rule you write on your own decision is yours, and it must lie outside
  the owner-controlled areas listed above: there you do not add a rule on
  your own, you propose it in your final answer.
<!-- mml-protocol:end -->

## Owner-controlled rules in this repository

This section is written for this repository and is not part of the copied protocol.

- The rules in these sections of this file are owner-controlled: «Repo scope & boundaries»,
  «Paths outside this repository», «Git workflow (у репо есть remote)», «Incoming requests
  (inbox)». A section that serves the same purpose under another name or in another language
  counts too.
- A plain description of how something is implemented stays yours to bring up to date, inside
  these sections as well.
- Decisions recorded in `darkfactory-vault` (`DF-…`, `ADR-…`) and their equivalents are
  architecture decisions in force. A rule in this file that cites one is owner-controlled.
- The protocol above and this section are owner-controlled. Removing or editing them is the
  owner's decision.
- A change to a rule you control goes into the same branch and PR as the work that caused it.
- This is a trial of the protocol. It applies as written until the owner reviews the trial and
  decides whether the protocol and this section stay, change or go.
