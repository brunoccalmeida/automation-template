# Business rules

The rules of the system under test that a test must respect, written by this project; `copier update` never changes this file. The main session reads it when it plans a mission, and `mission:reviewer` reads it when a change touches the behavior it describes. `CLAUDE.md` names it by path, not with an `@` import, so it costs no context in a mission that does not need it.

Write each rule as one sentence followed by concrete examples, edge cases included, the shape of Gherkin's `Rule` keyword ("one business rule that should be implemented", [Gherkin reference](https://cucumber.io/docs/gherkin/reference/#rule)). Use the same words as the people who own the system, and define them in the glossary ([Ubiquitous Language](https://martinfowler.com/bliki/UbiquitousLanguage.html)).

## Glossary

None yet.

## Rules

None yet. Example of the shape:

> **An account is locked after 3 consecutive failed logins.**
> - 2 failures, then the right password: the user logs in, and the count starts again.
> - A 3rd failure: the page says the account is locked, and the right password no longer logs in.
