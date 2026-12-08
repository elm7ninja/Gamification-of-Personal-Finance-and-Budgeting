const FinanceAPI = {
    dashboard: () => Auth.api('/api/dashboard/'),
    transactions: () => Auth.api('/api/transactions/'),

    createTransaction: data =>
        Auth.api('/api/transactions/', 'POST', data),

    updateTransaction: (id, data) =>
        Auth.api(`/api/transactions/${id}`, 'PATCH', data),

    deleteTransaction: id =>
        Auth.api(`/api/transactions/${id}`, 'DELETE'),

    createBudget: data =>
        Auth.api('/api/budgets/', 'POST', data),

    createGoal: data =>
        Auth.api('/api/savings/', 'POST', data),

    deposit: (id, amount) =>
        Auth.api(`/api/savings/${id}/deposit`, 'POST', {
            amount_cents: amount,
            request_id: crypto.randomUUID()
        }),

    renameMascot: name =>
        Auth.api('/api/mascot/', 'PATCH', {name}),

    checkin: () =>
        Auth.api('/api/mascot/checkin', 'POST')
};

function toCents(value) {
    const amount = Number(value);

    if (!Number.isFinite(amount) || amount <= 0) {
        throw new Error('Enter an amount greater than $0.');
    }

    const cents = Math.round(amount * 100);

    if (cents <= 0 || !Number.isSafeInteger(cents)) {
        throw new Error('Invalid monetary amount.');
    }

    return cents;
}

const categoryIcons = {
    'Food & Dining': '🍔',
    'Shopping': '🛍️',
    'Transportation': '🚗',
    'Entertainment': '🎬',
    'Rent': '🏠',
    'Utilities': '💡',
    'Income': '💰',
    'Savings': '💵'
};

let financeReady = false;

async function refreshFinanceData() {
    const [data, transactions] = await Promise.all([
        FinanceAPI.dashboard(),
        FinanceAPI.transactions()
    ]);

    state = {
        balance: data.balance_cents / 100,
        income: data.monthly_income_cents / 100,
        monthlyExpenses: data.monthly_expenses_cents / 100,

        goals: data.savings_goals.map(g => ({
            id: g.id,
            name: g.name,
            target: g.target_cents / 100,
            saved: g.saved_cents / 100
        })),

        budgets: data.budgets.map(b => ({
            id: b.id,
            name: b.category,
            limit: b.limit_cents / 100,
            spent: b.spent_cents / 100,
            icon: categoryIcons[b.category] || '💳'
        })),

        tx: transactions.map(t => ({
            id: t.id,
            name: t.description,
            category: t.category,
            amount: t.amount_cents / 100,
            type: t.kind,
            date: t.occurred_on,
            icon: categoryIcons[t.category] || '💳'
        })),

        name: data.mascot.name,
        xp: data.mascot.xp,
        lastCheckin: data.mascot.last_checkin,
        history: data.monthly_history,
        alerts: data.budget_alerts,
        mascot: data.mascot
    };

    render();

    $('stat-expenses').textContent =
        money(state.monthlyExpenses);

    $('checkin-button').disabled =
        !data.mascot.can_checkin;

    $('checkin-status').textContent =
        data.mascot.can_checkin
        ? 'You can check in today.'
        : !data.mascot.reward_eligible
        ? 'Set your income and stay within your budgets to earn XP.'
        : 'You have already checked in today.';

    const history = state.history;

    const max = Math.max(1, ...history.flatMap(h => [
        h.income_cents, h.expense_cents
    ]));

    $('chart').innerHTML = history.map(h => `
        <div class="barpair">
            <div class="bar b1"
                style="height:${h.income_cents / max * 100}%">
            </div>
            <div class="bar b2"
                style="height:${h.expense_cents / max * 100}%">
            </div>
        </div>
    `).join('');

    const axis = document.querySelector('.axis');

    if (axis) {
        axis.innerHTML = history.map(h =>
            `<span>${escapeHTML(h.month)}</span>`
        ).join('');
    }

    if (!history.length) {
        $('chart').textContent =
            'Add income and expenses to begin tracking.';
    }

    financeReady = true;
}

document.addEventListener(
    'financequest:authenticated',
    async () => {
        try {
            await refreshFinanceData();
        } catch (error) {
            financeReady = false;
            notify(error.message);
        }
    }
);

async function financialAction(button, action) {
    if (!financeReady) {
        return notify('Financial data is not ready yet.');
    }

    if (button.disabled) return;

    button.disabled = true;

    try {
        await action();
        await refreshFinanceData();
        return true;
    } catch (error) {
        notify(error.message);
        return false;
    } finally {
        button.disabled = false;

        if (button.id === 'checkin-button' && state.mascot) {
            button.disabled = !state.mascot.can_checkin;
        }
    }
}

function localDate() {
    const d = new Date();

    return [
        d.getFullYear(),
        String(d.getMonth() + 1).padStart(2, '0'),
        String(d.getDate()).padStart(2, '0')
    ].join('-');
}

$('income-button').onclick = async () => {
    await financialAction($('income-button'), async () => {
        const amount = toCents($('monthly-income').value);
        const month = localDate().slice(0, 7);

        const existing = state.tx.find(t =>
            t.type === 'income' &&
            t.name === 'Monthly income' &&
            t.date.startsWith(month)
        );

        if (existing) {
            await FinanceAPI.updateTransaction(existing.id, {
                amount_cents: amount
            });
        } else {
            await FinanceAPI.createTransaction({
                category: 'Income',
                description: 'Monthly income',
                kind: 'income',
                amount_cents: amount,
                occurred_on: localDate()
            });
        }

        notify('Monthly income saved!');
    });
};

$('budget-button').onclick = async () => {
    await financialAction($('budget-button'), async () => {
        const category = $('budget-category').value.trim();
        const amount = toCents($('budget-amount').value);

        if (!category) {
            throw new Error('Enter a budget category.');
        }

        await FinanceAPI.createBudget({
            category,
            limit_cents: amount
        });

        $('budget-category').value = '';
        $('budget-amount').value = '';

        notify('Budget saved!');
    });
};

$('expense-button').onclick = async () => {
    await financialAction($('expense-button'), async () => {
        const budget = state.budgets[
            Number($('expense-category').value)
        ];

        if (!budget) {
            throw new Error('Create a budget category first.');
        }

        const amount = toCents($('expense-amount').value);

        await FinanceAPI.createTransaction({
            category: budget.name,
            description: budget.name + ' purchase',
            kind: 'expense',
            amount_cents: amount,
            occurred_on: localDate()
        });

        notify('Expense recorded!');
    });
};

$('new-goal-button').onclick = async () => {
    await financialAction($('new-goal-button'), async () => {
        const name = $('new-goal-name').value.trim();
        const target = toCents($('new-goal-target').value);

        if (!name) {
            throw new Error('Enter a savings goal name.');
        }

        await FinanceAPI.createGoal({
            name,
            target_cents: target
        });

        $('new-goal-name').value = '';
        $('new-goal-target').value = '';

        notify('Savings goal created!');
    });
};

$('deposit-button').onclick = async () => {
    await financialAction($('deposit-button'), async () => {
        const goal = state.goals.find(g =>
            g.id === Number($('deposit-goal').value)
        );

        if (!goal) {
            throw new Error('Create a savings goal first.');
        }

        const amount = toCents($('deposit-amount').value);

        if (amount > Math.round(state.balance * 100)) {
            throw new Error('Insufficient available funds.');
        }

        await FinanceAPI.deposit(goal.id, amount);

        notify('Deposit saved! Your mascot is growing.');
    });
};

$('name-button').onclick = async () => {
    await financialAction($('name-button'), async () => {
        const name = $('mascot-name').value.trim();

        if (!name) {
            throw new Error('Enter a mascot name.');
        }

        await FinanceAPI.renameMascot(name);

        notify('Mascot name updated!');
    });
};

$('checkin-button').onclick = async () => {
    await financialAction($('checkin-button'), async () => {
        await FinanceAPI.checkin();

        notify('You earned 10 mascot XP!');
    });
};

$('reset-button').remove();


const originalRefreshFinanceData = refreshFinanceData;

refreshFinanceData = async function () {
    await originalRefreshFinanceData();

    $('monthly-income').value = state.income || '';

    const allocated = state.budgets.reduce(
        (sum, budget) => sum + budget.limit, 0
    );

    const remaining = state.income - allocated;

    $('budget-allocation').textContent =
        'Monthly income: ' + money(state.income) +
        ' | Allocated: ' + money(allocated) +
        ' | Unallocated: ' + money(remaining);

    $('budget-allocation').style.color =
        remaining < 0 ? '#dc2626' : '#16845b';

    if (!state.goals.length) {
        $('dash-goals').textContent =
            'Create your first savings goal to get started.';

        $('savings-goals').textContent =
            'You have no savings goals yet.';
    }

    if (!state.tx.length) {
        $('dash-tx').textContent =
            'No transactions recorded yet.';
    }

    if (!state.budgets.length) {
        $('budget-list').textContent =
            'Create your first monthly budget.';
    }
};


$('animal-button').onclick = async () => {
    await financialAction($('animal-button'), async () => {
        await Auth.api('/api/mascot/animal', 'PATCH', {
            animal: $('animal-choice').value
        });

        notify('Your companion has been customized!');
    });
};

const refreshWithAnimal = refreshFinanceData;

refreshFinanceData = async function () {
    await refreshWithAnimal();

    $('animal-choice').value =
        state.mascot.animal || 'chicken';
};

function renderTransactionControls() {
    const list = $('all-tx');

    const transactions = state.tx.filter(t =>
        txFilter === 'all' || t.type === txFilter
    );

    const rows = list.querySelectorAll('.transaction');

    rows.forEach((row, index) => {
        const transaction = transactions[index];

        if (!transaction || transaction.type === 'saving') {
            return;
        }

        if (row.querySelector('.transaction-actions')) {
            return;
        }

        const actions = document.createElement('div');
        actions.className = 'transaction-actions';

        const edit = document.createElement('button');
        edit.className = 'btn secondary';
        edit.textContent = 'Edit';

        const remove = document.createElement('button');
        remove.className = 'btn danger-button';
        remove.textContent = 'Delete';

        edit.onclick = async () => {
            const amount = prompt(
                'Enter the corrected amount ($):',
                transaction.amount
            );

            if (amount === null) return;

            await financialAction(edit, async () => {
                await FinanceAPI.updateTransaction(
                    transaction.id,
                    {amount_cents: toCents(amount)}
                );

                notify('Transaction updated!');
            });
        };

        remove.onclick = async () => {
            if (!confirm('Delete this transaction?')) return;

            await financialAction(remove, async () => {
                await FinanceAPI.deleteTransaction(
                    transaction.id
                );

                notify('Transaction deleted!');
            });
        };

        actions.append(edit, remove);
        row.appendChild(actions);
    });
}

const renderBeforeControls = render;

render = function () {
    renderBeforeControls();
    renderTransactionControls();
};


const renderBeforeBudgetColors = render;

render = function () {
    renderBeforeBudgetColors();

    const cards = $('budget-list').querySelectorAll('.goalcard');

    cards.forEach((card, index) => {
        const budget = state.budgets[index];
        const fill = card.querySelector('.fill');

        if (!budget || !fill) return;

        const percent = budget.limit > 0
            ? budget.spent / budget.limit * 100
            : 0;

        fill.style.background =
            percent >= 100 ? '#dc2626' :
            percent >= 80 ? '#d97706' :
            '#16a34a';
    });
};

