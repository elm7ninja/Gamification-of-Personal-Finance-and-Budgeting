# FinanceQuest v1.0.0

## Gamification of Personal Finance and Budgeting

California State University, Fullerton
Department of Computer Science
CPSC 362 - Software Engineering
Fall 2026

## Overview

FinanceQuest is an interactive financial education simulator
designed to encourage healthy financial habits through budgeting,
expense tracking, savings goals, and gamification.

Users manage simulated finances and grow a customizable animal
companion as they progress toward their savings goals.

No real bank accounts are connected, and no actual money
is transferred.

## Development Team

| Name | Primary Role | Supporting Role |
| --- | --- | --- |
| John Lucas | Project Lead & Manager | Backend Developer |
| Joseph Gress | Documentation & Technical Writer | Frontend Developer |
| Miles Martinez | Backend Developer | Frontend Developer |
| Luke Nguyen | Frontend Developer | Quality Assurance & Testing |
| Jimmy To | UI/UX Designer | Documentation & Technical Writer |
| Christopher Tonches | Quality Assurance & Testing | Backend Developer |

## Development Methodology

Waterfall Development Methodology

## Features

- User registration, login, and logout
- Interactive financial dashboard
- Monthly income management
- Custom monthly budgets
- Expense recording
- Transaction editing, deletion, and filtering
- Savings goals and simulated deposits
- Customizable animal mascots
- Four mascot growth stages
- Daily XP rewards
- Financial achievements
- Budget alerts at 80% and 100%
- In-app financial notifications
- Optional desktop notifications while the app is open
- Persistent user-specific financial data
- About page and development team credits

## Technologies

- Python
- Flask
- SQLite
- HTML5
- CSS3
- JavaScript
- Pytest
- Node.js
- Git and GitHub

## Installation

From the repository root:

    cd financequest
    python -m venv .venv

Activate the virtual environment on Windows Git Bash:

    source .venv/Scripts/activate

On macOS or Linux:

    source .venv/bin/activate

Install dependencies:

    python -m pip install -r requirements.txt
    python -m pip install pytest

## Running FinanceQuest

    python app.py

Open your browser:

    http://127.0.0.1:5000

The SQLite database is initialized automatically.

Register an account to begin your financial simulation.

## Mascot Growth System

| Stage | Savings Progress |
| --- | --- |
| Stage 1 | 0-24% |
| Stage 2 | 25-54% |
| Stage 3 | 55-89% |
| Stage 4 | 90-100% |

Users can customize their companion by selecting a chicken,
dog, cat, or dragon and choosing a unique mascot name.

Growth is determined by average savings goal completion.

Eligible users can also earn 10 XP once per day
through responsible spending check-ins.

## Security and Validation

- Password hashing
- Session-based authentication
- User-specific database queries
- Parameterized SQL queries
- CSRF protection
- Financial input validation
- Available savings balance validation
- Duplicate deposit request protection
- Duplicate daily reward prevention

Private database files and local session secrets
are excluded from Git.

## Automated Testing

Python backend tests:

    python -m pytest -q

JavaScript tests:

    node --test tests/test_financequest.test.cjs

Verified results:

| Test Suite | Passed | Failed |
| --- | --- | --- |
| Python | 75 | 0 |
| JavaScript | 18 | 0 |
| Total | 93 | 0 |

Manual browser testing was also completed for the
core financial simulation workflow.

## Demonstration

1. Register an account.
2. Enter a monthly income of $2,800.
3. Create a Food & Dining budget of $400.
4. Record a $320 expense.
5. Observe the 80% budget warning.
6. Create a $500 savings goal.
7. Deposit $150 to reach 30% progress.
8. Deposit another $150 to reach 60%.
9. Deposit another $200 to complete the goal.
10. Observe mascot growth and achievements.
11. Customize the mascot.
12. Complete an eligible daily XP check-in.
13. Log out and log back in to verify persistence.
14. View the About FinanceQuest page.

## Disclaimer

FinanceQuest is an educational software engineering
project, not a production banking application or
financial advisory service.

## Credits

Copyright 2026 FinanceQuest Development Team.

Designed and developed by computer science students
at California State University, Fullerton.
