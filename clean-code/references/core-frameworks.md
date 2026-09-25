# Clean Code — Core Frameworks & Mental Models

Load when you need the one-line summary of a principle, or when the routing table in
`SKILL.md` points at chapter `ch01`, `ch12`, or `ch17` and you want the compressed version
first. For anything beyond a one-liner, read the chapter file.

Clean Code is a discipline of *care*: code is read far more than it is written
(reading:writing ≈ 10:1), so optimize for the reader. Below are the author's named, reusable
frameworks — apply them, don't just recall them.

**Professionalism & attitude**
- **The Boy Scout Rule** — Leave the campground cleaner than you found it. Every check-in makes one small, safe improvement (rename, extract, de-dupe). Cumulatively this prevents rot; you never need a "Grand Redesign in the Sky".
- **LeBlanc's law** — "Later equals never." Refactoring deferred to "later" is refactoring never done. Fix it where you stand.
- **The Primal Conundrum** — Making a mess to hit a deadline *guarantees* you miss it; the only way to go fast is to keep the code clean. Refuse requirements that force chaos (Semmelweis hand-washing analogy).

**Naming (Ch 2)**
- **Use Intention-Revealing Names** — a name should answer why it exists, what it does, how it is used. `int daysSinceCreation` > `int d`.
- **Avoid Disinformation / Encodings** — no `aix`/`sz` noise, no Hungarian `m_`, no type encodings (`strName`) — the language/IDE already knows types.
- **Make Meaningful Distinctions / Pronounceable / Searchable names** — `source` vs `destination`, not `a1`/`a2`; `Customer` not `Cust`.
- **One word per concept** — don't mix `fetch`/`get`/`retrieve` for the same idea.

**Functions (Ch 3)**
- **Small! + Do One Thing** — a function does one thing, does it well, does it only. Steps inside it are one level of abstraction below its name.
- **The Step-down Rule** — code reads top-down like a narrative; each function is followed by the next level of detail.
- **Few arguments (≤ 3)** — niladic > monadic > dyadic > triadic; avoid output arguments (mutate the receiver, not a param); **no flag arguments** (a boolean means the function does two things — split it).
- **Command-Query Separation** — either do something or answer something, not both.
- **Don't repeat yourself** — duplication is a missed abstraction; DRY at function level first.

**Comments (Ch 4)**
- **Comments do not make up for bad code** — express intent in code, not in commentary.
- **Good comments only**: legal/license, informative, explanation of intent, clarification, warning of consequences, TODO (with discipline), amplification of importance, javadoc for public APIs.
- **Bad comments**: mumbling, redundant, misleading, mandated noise, journal/change-history, position markers, commented-out code (delete it — VCS remembers).

**Formatting (Ch 5)**
- **The Newspaper Metaphor** — a source file reads like a newspaper: headline (name) first, high-level concepts, details downward.
- **Vertical Distance / Ordering** — declare variables and private helpers close to where they are used; callable functions sit above the functions that call them.

**Objects vs Data Structures (Ch 6)**
- **Data/Object Anti-Symmetry** — objects hide data and expose behavior; data structures expose data and have no meaningful behavior. Don't force one into the other.
- **The Law of Demeter (shy code)** — a method should talk only to its friends, not friends-of-friends: avoid `a.getB().getC().doX()`. Use adapters/helpers to expose needed services.

**Error Handling (Ch 7)**
- **Use Exceptions, not return codes** — write `try-catch-finally` first; wrap third-party APIs so you control the boundary.
- **Special Case Pattern** — return a special object (e.g. a null-safe implementation) instead of `null`.
- **Never return null; never pass null** — both are an Open Invitation to a null-reference crash.

**Boundaries (Ch 8)**
- **Learning Tests** — write tests against third-party APIs you adopt to lock in behavior and detect version drift.
- **Adapter at the boundary** — hide foreign interfaces (e.g. `Map`) behind your own small types.

**Unit Tests (Ch 9)**
- **The Three Laws of TDD** — (1) write no production code until a failing test exists; (2) write only enough test to fail; (3) write only enough production code to pass.
- **F.I.R.S.T.** — tests are Fast, Independent, Repeatable, Self-Validating, Timely.
- **Tests are as clean as production** — no duplication, one concept per test; messy tests rot the suite and kill the safety net.

**Classes (Ch 10)**
- **Single Responsibility Principle (SRP)** — a class has one reason to change; small classes with high cohesion.
- **Organize for change** — isolate likely-varying parts behind interfaces/factories.

**Systems (Ch 11)**
- **Separate constructing a system from using it** — `main` builds, the rest runs; use Dependency Injection / Abstract Factory so modules don't know how their collaborators are made.

**Emergence / Simple Design (Ch 12)**
- **The Four Rules of Simple Design** (in priority order): (1) passes all tests; (2) contains no duplication; (3) expresses intent (small, well-named); (4) minimizes classes/methods. Test-driven emergence: keep the system running green while refining.

**Concurrency (Ch 13)**
- **SRP + Concurrency** — keep concurrent code and non-concurrent code in separate classes.
- **Limit the scope of data / Use copies / Threads move data** — share as little mutable state as possible; confine data to single threads or use immutable copies.

**Smells & Heuristics (Ch 17)**
- **DRY [G5]**, **ONE SWITCH rule [G23]** (at most one switch per type, producing polymorphic objects), **Feature Envy [G14]** (a method reaches into another object's data — move it), **Magic Numbers [G25]**, **Selector Arguments [G15]**. Use the C/E/F/G/J/N/T taxonomy as a review checklist.
