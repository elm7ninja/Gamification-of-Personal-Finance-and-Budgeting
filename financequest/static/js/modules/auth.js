const Auth = (() => {
    let user = null;

    async function api(path, method = 'GET', data) {
        const options = {
            method,
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json'
            }
        };

        if (data !== undefined) {
            options.body = JSON.stringify(data);
        }

        if (['POST', 'PATCH', 'PUT', 'DELETE'].includes(method)) {
            const tokenResponse = await fetch('/api/csrf', {
                credentials: 'same-origin',
                cache: 'no-store'
            });

            if (!tokenResponse.ok) {
                throw new Error('Unable to verify security token');
            }

            const tokenData = await tokenResponse.json();

            options.headers['X-CSRF-Token'] =
                tokenData.csrf_token;
        }

        const response = await fetch(path, options);
        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || 'Request failed');
        }

        return result;
    }

    async function register(name, email, password) {
        await api('/api/auth/register', 'POST', {
            display_name: name,
            email,
            password
        });

        return await currentUser();
    }

    async function login(email, password) {
        await api('/api/auth/login', 'POST', {
            email,
            password
        });

        return await currentUser();
    }

    async function logout() {
        await api('/api/auth/logout', 'POST');
        user = null;
    }

    async function currentUser() {
        const response = await fetch('/api/auth/me', {
            credentials: 'same-origin'
        });

        if (response.status === 401) {
            user = null;
            return null;
        }

        if (!response.ok) {
            throw new Error('Unable to verify session');
        }

        user = await response.json();
        return user;
    }

    return {
        api,
        register,
        login,
        logout,
        currentUser,
        getUser: () => user
    };
})();

document.addEventListener('DOMContentLoaded', async () => {
    const app = document.querySelector('.app');
    app.style.display = 'none';

    const screen = document.createElement('div');
    screen.id = 'auth-screen';

    screen.innerHTML = `
        <div class="auth-card">
            <h1>FinanceQuest</h1>
            <p>Personal finance made rewarding</p>
            <h2 id="auth-title">Welcome back</h2>

            <form id="auth-form">
                <input id="auth-name" class="field"
                    placeholder="Display name" hidden>

                <input id="auth-email" class="field"
                    type="email" placeholder="Email address"
                    autocomplete="email" required>

                <input id="auth-password" class="field"
                    type="password" placeholder="Password"
                    autocomplete="current-password" required>

                <button class="btn" id="auth-submit"
                    type="submit">Log in</button>
            </form>

            <p id="auth-error" role="alert"></p>

            <button class="btn ghost" id="auth-toggle">
                Create an account
            </button>
        </div>
    `;


    const aboutLink = document.createElement('a');
    aboutLink.href = '/about';
    aboutLink.className = 'auth-about-link';
    aboutLink.textContent = 'About FinanceQuest · Meet the creators';
    screen.querySelector('.auth-card').appendChild(aboutLink);

    document.body.appendChild(screen);

    const $auth = id => document.getElementById(id);
    let registering = false;

    function showApp(user) {
        screen.style.display = 'none';
        app.style.display = '';

        const profile = document.querySelector('.profile');

        if (profile) {
            profile.textContent = user.display_name;

            const logout = document.createElement('button');
            logout.className = 'btn secondary';
            logout.textContent = 'Log out';
            logout.style.marginLeft = '10px';

            logout.onclick = async () => {
                try {
                    await Auth.logout();
                    window.location.reload();
                } catch (error) {
                    alert(error.message);
                }
            };

            profile.appendChild(logout);
        }

        document.dispatchEvent(
            new CustomEvent('financequest:authenticated', {
                detail: user
            })
        );
    }

    $auth('auth-toggle').onclick = () => {
        registering = !registering;

        $auth('auth-title').textContent =
            registering ? 'Create your account' : 'Welcome back';

        $auth('auth-name').hidden = !registering;
        $auth('auth-name').required = registering;

        $auth('auth-password').autocomplete =
            registering ? 'new-password' : 'current-password';

        $auth('auth-submit').textContent =
            registering ? 'Register' : 'Log in';

        $auth('auth-toggle').textContent =
            registering ? 'Already have an account? Log in'
                        : 'Create an account';

        $auth('auth-error').textContent = '';
    };

    $auth('auth-form').onsubmit = async event => {
        event.preventDefault();

        const email = $auth('auth-email').value.trim();
        const password = $auth('auth-password').value;
        const name = $auth('auth-name').value.trim();

        $auth('auth-error').textContent = '';
        $auth('auth-submit').disabled = true;

        try {
            const user = registering
                ? await Auth.register(name, email, password)
                : await Auth.login(email, password);

            $auth('auth-password').value = '';
            showApp(user);
        } catch (error) {
            $auth('auth-error').textContent = error.message;
        } finally {
            $auth('auth-submit').disabled = false;
        }
    };

    try {
        const user = await Auth.currentUser();
        if (user) showApp(user);
    } catch (error) {
        $auth('auth-error').textContent = error.message;
    }
});
