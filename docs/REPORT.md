# HallMess – Project Report (CSE 3206, CO4)

## 1. Problem and users
University hall dining is run on paper registers: students tell the mess manager they will skip meals, the manager
tracks bazaar spending in a notebook and computes each student's bill by hand each month. Errors and disputes are common.
Users: **Student**, **Mess Manager**, **Hall Provost (read-only)**.

## 2. Requirements
### Functional (FR)
| ID | Requirement |
|----|-------------|
| FR1 | Manager registers members (name, room, 11-digit phone) |
| FR2 | Student turns a lunch/dinner on/off; blocked within 6 h of serving time |
| FR3 | Manager records daily bazaar expenses; monthly total is computed |
| FR4 | Manager tracks stock; low-stock alert when quantity <= threshold |
| FR5 | System generates monthly bills with a selectable pricing rule |
| FR6 | Student pays the bill via bKash or Nagad; double payment rejected |
| FR7 | Notices can be posted; bill/payment/low-stock events create notifications and SMS |
### Non-functional (NFR)
Persistence (SQLite file) · Extensibility (patterns, <= 1 new class per extension) · Reliability (no HTTP 500 on any
input - verified by Schemathesis fuzzing) · Testability (>= 85 % coverage gate in CI; actual 100 %) · Usability (single-page UI + Swagger) · Performance (API calls < 100 ms for a 500-member hall).
### User stories
- As a student I want to switch off tomorrow's lunch so I am not charged for it.
- As a manager I want to be warned when rice is low so I can buy before it runs out.
- As a manager I want to switch the pricing rule (uniform / fixed+variable / subsidised) without code changes.
- As a student I want an SMS with my bill so I do not have to ask the manager.
### Use case (UC-5 Generate monthly bill)
Actor: Manager. Pre: members and expenses exist. Main flow: choose month + rule -> system counts meals per member ->
strategy computes bills -> bills stored -> event `bill_generated` -> SMS + notice sent. Alt: no members -> 422.

## 3. Prototype
Working single-page prototype at `/` (add member form + live list). Wireframe of the target dashboard:

    +------------------------------------------------+
    | HallMess            [Members][Meals][Bazaar]   |
    | Add member: [name][room][phone] (Add)          |
    | - Rafi  Room B-204     meals this month: 59    |
    | - Tania Room B-210     bill: 2950 (Pay)        |
    | Notices: Low stock: rice (3 left)              |
    +------------------------------------------------+

## 4. Process model: Incremental (with Agile-style short iterations)
Modules are independent and each delivers value on its own: Members -> Meals -> Bazaar -> Billing -> Payments -> Notices
(six increments, each merged by PR with tests). *Rejected:* **Waterfall** - requirements (e.g. pricing rules) kept
changing after seeing early bills; **pure Scrum** - one-person team, ceremonies add overhead without benefit.

## 5. Design patterns
| Pattern (category) | Problem solved | Rejected alternative |
|---|---|---|
| **Strategy** (behavioral) - `RateStrategy` | Pricing rules differ between halls/months; avoid an `if/elif` chain in `BillingService` | Inheritance via `BillingService` subclasses per rule: couples rule to service, cannot switch at runtime |
| **Observer** (behavioral) - `EventBus` | Services (stock, billing) must trigger SMS/notices without knowing about them | Direct calls from services into the notifier: circular dependencies, hard to mock |
| **Factory Method** (creational) - `NotificationFactory` | Callers need a channel (in-app/SMS) without constructing it or its dependencies | A `Notification` constructor with a `type` flag: giant conditional in every caller |
| **Adapter** (structural) - `BkashAdapter`, `NagadAdapter` | bKash and Nagad clients have different method names/response shapes | Calling vendor SDKs directly in `BillingService`: vendor lock-in, impossible to unit test |

Categories covered: creational, structural, behavioral (3 > required 2).

### UML class diagram
![UML class diagram](uml_class_diagram.png)

*Figure 1 - Class diagram. Blue = Strategy, green = Adapter, orange = Factory Method, pink = Observer. Source: `docs/uml_class_diagram.dot` (Graphviz).*

## 6. Testing
- **TDD:** each module was written red -> green -> refactor (see commit messages `test:` then `feat:` in Git history).
- **Mocks** (`unittest.mock`): payment vendor clients (`Mock().create_payment`), SMS sender, the system clock
  (cutoff logic), event handlers (`assert_called_once_with`). The DB is an isolated in-memory SQLite per test.
- **Selenium:** `tests/e2e/test_ui_selenium.py` (add member, invalid phone error).
- **Coverage summary (`pytest --cov=app`):** 43 tests passed, 2 Selenium tests need Chrome (run in CI); 305 statements, 100 % covered.
- **CI:** GitHub Actions runs tests with a coverage gate (85 %) plus the Schemathesis job.

## 7. New tool: OpenAPI + Schemathesis (property-based API fuzzing)
*Why:* the sessional covered unit tests and Selenium, but nothing that checks the *API contract*. FastAPI generates an
OpenAPI spec for free, and Schemathesis generates thousands of requests from it.
*Compared with:* **Postman/Newman** (hand-written cases, no generation), **Swagger UI alone** (documentation, no testing).
*Real use in the project:* the first run reported 36 failures: HTTP 500 for ids larger than SQLite's 64-bit integer, 500 for
year/month 0 (`calendar` crash), a `false` boolean silently accepted as quantity `0.0`, and undocumented status codes.
I added bounds validation, a strict model, a phone regex and documented 402/404/409/422. Re-run with the CI check set: 1,309 generated cases, 1,309 passed (Figure 8).
The remaining default-mode findings are business-rule rejections (e.g. "nothing due") that a static schema cannot express.
The job now runs in CI on every PR.

## 8. Configuration management
Conventions in `docs/GIT_WORKFLOW.md`: branches `feature/<module>`, `fix/<bug>`, `test/<area>`, `docs/<topic>`;
Conventional Commits (`feat:`, `test:`, `fix:`, `docs:`, `ci:`); PRs need one review; one PR accepted, one revised, one
rejected; a deliberate merge conflict in `app/main.py` (two modules adding routes) resolved by keeping both.
Evidence is in section 9 (replace the placeholders with your own GitHub screenshots).

## 9. Screenshots and evidence

### 9.1 Application (real captures of the running app)
![Home page](screenshots/01_home_empty.png)
*Figure 2 - Home page before any member exists.*

![Validation error](screenshots/02_validation_error.png)
*Figure 3 - Phone number with 2 digits is rejected; the page shows the reason (FR1, NFR reliability).*

![Members added](screenshots/03_members_added.png)
*Figure 4 - Two members added; persistent list loaded from SQLite.*

![Bill JSON](screenshots/04_bill_json.png)
*Figure 5 - Generated bill for member 1 (December 2026, uniform strategy) after payment through the bKash adapter: `paid` equals `amount` (FR5, FR6).*

![Notices](screenshots/05_notices_json.png)
*Figure 6 - Notices created automatically by Observer events: low stock, bills ready, payment received (FR4, FR7).*

### 9.2 Test evidence
![pytest coverage](screenshots/07_pytest_coverage.png)
*Figure 7 - 43 tests passed, 100 % statement coverage (305 statements). The 2 Selenium tests need Chrome and run in CI.*

![Schemathesis](screenshots/08_schemathesis_ci.png)
*Figure 8 - Schemathesis with the CI check set: Coverage, Fuzzing and Stateful phases all passed (1,309 cases).*

### 9.3 Git and GitHub evidence (INSERT YOUR OWN SCREENSHOTS)
- Figure 9 - Branch list showing `feature/...` names
- Figure 10 - Pull request list: accepted, revised, rejected
- Figure 11 - A review comment and the follow-up fix commit
- Figure 12 - Merge conflict markers and the resolved merge commit
- Figure 13 - GitHub Actions run (green) for the test and contract jobs
- Figure 14 - Swagger UI page `/docs` of the running app

### 9.4 AI-assistance disclosure
An AI assistant (Claude) was used to draft the initial code, tests and documents. I reviewed, ran and can explain every
file (see viva notes in LEARNING_LOG.md). Commits reflect my own work on top of that. *(Edit to match what you really did.)*
