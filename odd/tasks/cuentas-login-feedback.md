# Clear Spanish login feedback

## Objective and authorization
Improve login form feedback as requested: consistent Spanish messages, clear field errors and an accessible generic credential error. Preserve authentication, session rotation, safe redirects and non-disclosure of account existence.

## Scope
Only login form/template, focused tests and test documentation. No global language changes, administrative forms, other applications, database files, navigation contrast, installs or remote publication.
Existing branch: `feature/cuentas`; implementation base: `e72c332920d934f5e6f8b0a9fa50229d1916d9ff`.

## Work unit
- [x] LF1: implement Spanish login feedback with observed RED/GREEN, regression checks, documentation and a local Conventional Commit.
Route: delegated direct; preparatory reading and multiple nontrivial files require one writer.
Forecast: 180–300 authored changed lines, advisory only. Strategy: `ask-on-risk`; no push, PR or merge authorized.

## Acceptance and verification
Required/length/authentication errors are Spanish even with English active locale. Errors identify affected fields accessibly, with no password echo or account-existence disclosure. Valid role login, password whitespace, CSRF, next redirects and session behavior remain unchanged.
Default test-first policy applies: `venv/Scripts/python.exe manage.py test cuentas.tests.test_mensajes_login --verbosity 1` must show meaningful RED then GREEN.
Run `manage.py test cuentas.tests.test_acceso cuentas.tests.test_mi_cuenta --verbosity 1`, full `manage.py test --verbosity 1`, `manage.py check`, `manage.py makemigrations --check --dry-run`, and `git -c core.whitespace=cr-at-eol diff --check`.
Use `DJANGO_DB_NAME=:memory:` and `DJANGO_DEBUG=1`. Source normalization precedes final verification. Browser checks are not claimed unless observed.
RDD is globally on; native assessment and exact continuations remain required where applicable. Existing native selection operation is unavailable; no approval inferred.

## Progress and recovery
Implemented Spanish email-format/length/null-character errors, accessible field alerts and a styled generic credential banner. Required/credential messages and authentication protections were preserved; `novalidate` makes server-rendered messages authoritative. No global language or view changes.
Meaningful RED: eight tests, 12 assertion failures and zero errors. Final GREEN: eight focused tests passed; parent repeated eight successfully. Access/own-account regression: 41 passed. Full suite: 231 passed. Checks, migration detection and whitespace passed.
Independent verification: 28 feedback/authentication tests passed and `check` clean; no confirmed defects. HTML error association is tested, not browser/screen-reader behavior.
Implementation/tests/documentation: 209 additions and six deletions (215 authored lines), excluding this tracking file. Native assessment initially unassessable due to new untracked test/task files; no native approval claimed. Committed LF1 assessment: medium, 244 authored lines, `review_due=false`, `under_budget`; retained as a pending slice rather than claiming approval.
Existing global/per-account locale, administrative forms, navigation contrast and local databases untouched. Ignored `.codegraph/` metadata was created by the writer's installed harness; no index cleanup or source changes outside allowed paths were performed.
Commit: `78e17a6347f206f8317d252ce1186d25007147f1` (`fix(cuentas): clarify Spanish login form feedback`). Initial full Engram mirror 710 read back successfully; final mirror update planned after this record.
Next: browser/screen-reader validation remains unexecuted; no remote publication authorized. Earlier account-review availability remains unresolved independently of this under-budget slice.
