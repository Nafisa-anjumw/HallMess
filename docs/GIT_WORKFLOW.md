# Git Workflow - Version B

# Git workflow - do these yourself so the history is genuinely yours

## Setup
    git init -b main && git add . && git commit -m "chore: project skeleton and requirements"
    git remote add origin https://github.com/<you>/hallmess.git && git push -u origin main
    git checkout -b develop && git push -u origin develop

## One feature = one branch (naming: feature/<module>)
For each module in order (members, meals, bazaar, billing, payments, notices):
    git checkout -b feature/members develop
    # RED:   write tests/test_members.py -> run pytest (fails)     git commit -m "test: members validation (red)"
    # GREEN: write app/members.py        -> pytest passes          git commit -m "feat: member service (green)"
    # REFACTOR                                                      git commit -m "refactor: extract phone check"
    git push -u origin feature/members   # open a PR into develop on GitHub

## Required PR evidence
| PR | Outcome | How to produce it |
|----|---------|-------------------|
| feature/meals | **Accepted** | Ask a friend (or a second GitHub account) to review + approve |
| feature/billing | **Revised** | Reviewer asks "rounding bug when meals = 0"; you push a fix commit, then approved |
| feature/sms-direct | **Rejected** | Branch that calls the SMS API from BillingService; reviewer closes it citing the Observer pattern |

## Merge conflict (required)
    git checkout -b feature/bazaar develop      # add bazaar routes at the end of create_app() in app/main.py
    git checkout -b feature/notices develop     # add notice routes at the SAME place
    # merge bazaar first, then:
    git checkout feature/notices && git merge develop     # CONFLICT in app/main.py
    # open file, keep BOTH route blocks, delete <<<<<<< ======= >>>>>>> markers
    git add app/main.py && git commit -m "merge: resolve route conflict, keep bazaar and notices routes"
Write a 3-line note in the PR: what conflicted, why, how you resolved it, how tests confirmed it.

## Release
    git checkout main && git merge --no-ff develop && git tag v1.0.0 && git push --follow-tags
