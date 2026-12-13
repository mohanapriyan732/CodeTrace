# UI Localization and Session Recovery

## Current state

### Navigation

The navbar remains English-only. A partial English/Tamil navigation toggle was added and then removed because translating only the navigation chrome was misleading; a useful Tamil UI needs every screen translated consistently.

### Session/cookie notice

- A bilingual notice in `frontend/src/App.jsx` explains that sessions are tied to the browser, that clearing cookies or site data may permanently hide earlier sessions, and that secure account recovery is not available yet.
- The notice is dismissible and the dismissal is stored in `localStorage` under `noevanta_session_notice_dismissed`.
- No authentication, ownership, cookie, database, or session-recovery semantics were changed.

## What remains untranslated

The project has content-language support (English/Tamil for AI-generated learning content), but no full UI i18n framework. All interface chrome and page copy remain in English except the bilingual session notice:

- Navigation labels.
- Dashboard headings, metric cards, and session-list labels.
- Study Mode panel headings, upload/paste controls, and status/error strings.
- Programming Viva headings, action buttons, and status/error strings.
- Setup, landing-page, and replay-page body copy.

A full UI localization pass would need a shared language context and translation of each screen, with visual checks for Tamil text wrapping.

## Secure recovery

There is no secure account-recovery mechanism yet. The owner identity is an HttpOnly cookie, and there is no safe public endpoint to restore it. The notice tells users to keep the same browser and avoid clearing site data. A real recovery feature would require a deliberate authentication design, which was out of scope for this sprint.
