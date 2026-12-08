let previousNotifications = null;

function setupNotifications() {
    if (document.getElementById('notification-bell')) return;

    const profile = document.querySelector('.profile');

    const container = document.createElement('div');
    container.className = 'notification-container';

    container.innerHTML = `
        <button id="notification-bell"
            class="btn secondary"
            aria-label="Financial notifications"
            aria-expanded="false">
            🔔 <span id="notification-count">0</span>
        </button>

        <div id="notification-panel" hidden>
            <h3>Notifications</h3>
            <p class="sectiondesc">
                Stay informed about your financial progress.
            </p>
            <div id="notification-list"></div>
            <button class="btn secondary"
                id="desktop-notifications">
                Enable desktop notifications
            </button>
        </div>
    `;

    profile.prepend(container);

    $('notification-bell').onclick = () => {
        const panel = $('notification-panel');
        panel.hidden = !panel.hidden;
        $('notification-bell').setAttribute(
            'aria-expanded', String(!panel.hidden)
        );
    };

    $('desktop-notifications').onclick = async () => {
        if (!('Notification' in window)) {
            return notify('Desktop notifications are not supported.');
        }

        try {
            const permission =
                await Notification.requestPermission();

            notify(permission === 'granted'
                ? 'Desktop notifications enabled!'
                : 'Desktop notifications not enabled.');
        } catch {
            notify('Unable to enable desktop notifications.');
        }
    };
}

function updateNotifications() {
    setupNotifications();

    const messages = [];

    function add(id, icon, title, description, type) {
        messages.push({
            id, icon, title, description, type
        });
    }

    if (state.income <= 0) {
        add(
            'income', '💰', 'Set your income',
            'Enter your monthly income to begin your journey.',
            'info'
        );
    }

    for (const alert of state.alerts || []) {
        add(
            'budget-' + alert.category + '-' + alert.level,
            '⚠️',
            alert.category + ' — ' + alert.level,
            alert.message,
            'warning'
        );
    }

    const allocated = state.budgets.reduce(
        (sum, b) => sum + b.limit, 0
    );

    if (allocated > state.income) {
        add(
            'allocation', '📊', 'Budget allocation warning',
            'Your planned budgets exceed your monthly income.',
            'warning'
        );
    }

    if (state.monthlyExpenses > state.income) {
        add(
            'overspending', '🚨', 'Overspending warning',
            'Your monthly expenses exceed your income.',
            'warning'
        );
    }

    if (state.income > 0 && state.balance < state.income * 0.1) {
        add(
            'low-balance', '💳', 'Low available balance',
            'Less than 10% of your monthly income remains available.',
            'warning'
        );
    }

    for (const goal of state.goals) {
        const progress = pct(goal.saved, goal.target);

        if (progress >= 100) {
            add(
                'goal-' + goal.id, '🏆',
                'Savings goal completed!',
                'You reached your ' + goal.name + ' goal.',
                'success'
            );
        } else if (progress >= 75) {
            add(
                'goal-close-' + goal.id, '🎯',
                'Almost there!',
                'Your ' + goal.name + ' goal is ' +
                    progress + '% complete.',
                'success'
            );
        }
    }

    if (stage() > 1) {
        add(
            'stage-' + stage(), '🐾',
            'Your companion is growing!',
            state.name + ' has reached growth stage ' + stage() + '.',
            'success'
        );
    }

    $('notification-count').textContent = messages.length;

    $('notification-list').innerHTML = messages.length
        ? messages.map(message => `
            <div class="financial-notification ${message.type}">
                <strong>
                    ${message.icon} ${escapeHTML(message.title)}
                </strong>
                <p>${escapeHTML(message.description)}</p>
            </div>
        `).join('')
        : '<p class="sectiondesc">You are all caught up!</p>';

    const current = new Set(messages.map(m => m.id));

    if (
        previousNotifications !== null &&
        'Notification' in window &&
        Notification.permission === 'granted'
    ) {
        for (const message of messages) {
            if (!previousNotifications.has(message.id)) {
                try {
                    new Notification(message.title, {
                        body: message.description
                    });
                } catch {
                    // In-app notifications remain available.
                }
            }
        }
    }

    previousNotifications = current;
}

const refreshWithNotifications = refreshFinanceData;

refreshFinanceData = async function () {
    await refreshWithNotifications();
    updateNotifications();
};
