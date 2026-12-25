/* 管理端只读数据库查看 */
(function () {
    'use strict';

    var state = {
        user: null,
        snapshot: null,
        selectedTable: 'car'
    };
    var dom = {};
    var toastTimer = null;

    function $(selector) {
        return document.querySelector(selector);
    }

    function escapeHtml(value) {
        if (value === null || value === undefined) {
            return '';
        }
        return String(value).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
    }

    function fetchJson(url, options) {
        return fetch(url, options).then(function (response) {
            if (!response.ok) {
                return response.json().catch(function () {
                    return {};
                }).then(function (body) {
                    return Promise.reject(new Error(body.message || ('请求失败：HTTP ' + response.status)));
                });
            }
            return response.json();
        });
    }

    function postJson(url, body) {
        return fetchJson(url, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(body || {})
        });
    }

    function toast(message, type) {
        dom.toast.textContent = message;
        dom.toast.className = 'toast' + (type === 'success' ? ' toast--ok' : '');
        dom.toast.hidden = false;
        if (toastTimer) {
            clearTimeout(toastTimer);
        }
        toastTimer = setTimeout(function () {
            dom.toast.hidden = true;
        }, 2800);
    }

    function init() {
        dom.loginSection = $('#loginSection');
        dom.workbench = $('#workbench');
        dom.userArea = $('#userArea');
        dom.loginForm = $('#loginForm');
        dom.loginUsername = $('#loginUsername');
        dom.loginPassword = $('#loginPassword');
        dom.loginError = $('#loginError');
        dom.loginBtn = $('#loginBtn');
        dom.limitSelect = $('#limitSelect');
        dom.refreshBtn = $('#refreshBtn');
        dom.databaseStats = $('#databaseStats');
        dom.tableTabs = $('#tableTabs');
        dom.tableTitle = $('#tableTitle');
        dom.tableDescription = $('#tableDescription');
        dom.tableCount = $('#tableCount');
        dom.databaseTableHead = $('#databaseTableHead');
        dom.databaseTableBody = $('#databaseTableBody');
        dom.toast = $('#toast');

        dom.loginForm.addEventListener('submit', onLogin);
        dom.refreshBtn.addEventListener('click', function () {
            loadDatabase();
        });
        dom.limitSelect.addEventListener('change', function () {
            loadDatabase();
        });
        dom.tableTabs.addEventListener('click', function (event) {
            var button = event.target.closest('button[data-table]');
            if (!button) {
                return;
            }
            state.selectedTable = button.dataset.table;
            renderDatabase();
        });
        loadSession();
    }

    function onLogin(event) {
        event.preventDefault();
        dom.loginError.hidden = true;
        dom.loginBtn.disabled = true;
        postJson('/api/auth/login', {
            username: dom.loginUsername.value.trim(),
            password: dom.loginPassword.value
        }).then(function (user) {
            if (user.role !== 'ADMIN') {
                throw new Error('只有管理员可以查看数据库');
            }
            state.user = user;
            dom.loginPassword.value = '';
            enterWorkbench();
        }).catch(function (error) {
            dom.loginError.textContent = error.message;
            dom.loginError.hidden = false;
        }).finally(function () {
            dom.loginBtn.disabled = false;
        });
    }

    function loadSession() {
        fetchJson('/api/auth/me').then(function (user) {
            if (user.role !== 'ADMIN') {
                showLogin('当前账号不是管理员，请使用管理员账号登录。');
                return;
            }
            state.user = user;
            enterWorkbench();
        }).catch(function () {
            showLogin();
        });
    }

    function showLogin(message) {
        state.user = null;
        dom.workbench.hidden = true;
        dom.loginSection.hidden = false;
        dom.userArea.innerHTML = '';
        if (message) {
            dom.loginError.textContent = message;
            dom.loginError.hidden = false;
        }
    }

    function enterWorkbench() {
        dom.loginSection.hidden = true;
        dom.workbench.hidden = false;
        renderUserArea();
        loadDatabase();
    }

    function renderUserArea() {
        if (!state.user) {
            dom.userArea.innerHTML = '';
            return;
        }
        dom.userArea.innerHTML = '<span class="user-chip">'
            + '<span class="user-chip__avatar">管</span>'
            + '<span class="user-chip__name">' + escapeHtml(state.user.displayName) + '</span>'
            + '<em class="user-chip__role">管理员</em></span>'
            + '<button type="button" class="icon-btn" id="logoutBtn">退出</button>';
        $('#logoutBtn').addEventListener('click', function () {
            postJson('/api/auth/logout', {}).then(function () {
                state.user = null;
                state.snapshot = null;
                dom.workbench.hidden = true;
                dom.loginSection.hidden = false;
                dom.userArea.innerHTML = '';
            });
        });
    }

    function loadDatabase() {
        dom.refreshBtn.disabled = true;
        fetchJson('/api/admin/database?limit=' + encodeURIComponent(dom.limitSelect.value))
            .then(function (snapshot) {
                state.snapshot = snapshot;
                if (!snapshot.tables.some(function (table) {
                    return table.name === state.selectedTable;
                })) {
                    state.selectedTable = snapshot.tables.length ? snapshot.tables[0].name : '';
                }
                renderDatabase();
                toast('数据库快照已刷新', 'success');
            }).catch(function (error) {
                toast(error.message);
            }).finally(function () {
                dom.refreshBtn.disabled = false;
            });
    }

    function renderDatabase() {
        if (!state.snapshot) {
            return;
        }
        var snapshot = state.snapshot;
        dom.databaseStats.innerHTML = [
            {value: snapshot.databaseType, label: '数据库类型'},
            {value: snapshot.tableCount, label: '业务表数量', unit: '张'},
            {value: Number(snapshot.totalRows).toLocaleString('zh-CN'), label: '当前记录总数', unit: '条'},
            {value: snapshot.limit, label: '每表最多显示', unit: '条'}
        ].map(function (card) {
            return '<div class="stat-card"><div class="stat-card__value">' + escapeHtml(card.value)
                + (card.unit ? '<small>' + escapeHtml(card.unit) + '</small>' : '')
                + '</div><div class="stat-card__label">' + escapeHtml(card.label) + '</div></div>';
        }).join('');

        dom.tableTabs.innerHTML = snapshot.tables.map(function (table) {
            return '<button type="button" class="database-tab'
                + (table.name === state.selectedTable ? ' is-active' : '')
                + '" data-table="' + escapeHtml(table.name) + '">'
                + '<strong>' + escapeHtml(table.label) + '</strong>'
                + '<small>' + escapeHtml(table.name) + ' · ' + table.count + ' 条</small></button>';
        }).join('');

        var table = snapshot.tables.find(function (item) {
            return item.name === state.selectedTable;
        });
        if (!table) {
            return;
        }
        dom.tableTitle.textContent = table.label + '（' + table.name + '）';
        dom.tableDescription.textContent = table.description;
        dom.tableCount.textContent = table.count + ' 条记录';
        dom.databaseTableHead.innerHTML = '<tr>' + table.columns.map(function (column) {
            return '<th>' + escapeHtml(column) + '</th>';
        }).join('') + '</tr>';

        if (!table.rows.length) {
            dom.databaseTableBody.innerHTML = '<tr><td colspan="' + Math.max(1, table.columns.length)
                + '" class="placeholder">当前表没有数据</td></tr>';
            return;
        }
        dom.databaseTableBody.innerHTML = table.rows.map(function (row) {
            return '<tr>' + table.columns.map(function (column) {
                var value = row[column];
                if (value === null || value === undefined) {
                    return '<td><span class="database-null">NULL</span></td>';
                }
                if (typeof value === 'boolean') {
                    value = value ? 'true' : 'false';
                } else if (typeof value === 'object') {
                    value = JSON.stringify(value);
                }
                var text = String(value);
                if (text.length > 180) {
                    text = text.substring(0, 180) + '…';
                }
                return '<td><span class="database-cell">' + escapeHtml(text) + '</span></td>';
            }).join('') + '</tr>';
        }).join('');
    }

    document.addEventListener('DOMContentLoaded', init);
})();
