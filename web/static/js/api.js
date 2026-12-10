/* ── PH EVENTZ — API client ────────────────────────────── */
(function (global) {
    'use strict';

    var TOKEN_KEY = 'ph-eventz-token';

    function getToken() {
        try { return localStorage.getItem(TOKEN_KEY); }
        catch (e) { return null; }
    }

    function setToken(t) {
        try {
            if (t) localStorage.setItem(TOKEN_KEY, t);
            else localStorage.removeItem(TOKEN_KEY);
        } catch (e) { }
    }

    function authHeader() {
        var t = getToken();
        return t ? { Authorization: 'Bearer ' + t } : {};
    }

    async function request(method, path, body) {
        var opts = {
            method: method,
            headers: Object.assign(
                { 'Content-Type': 'application/json', Accept: 'application/json' },
                authHeader()
            ),
        };
        if (body !== undefined) opts.body = JSON.stringify(body);
        var res = await fetch('/api' + path, opts);
        var data = null;
        try { data = await res.json(); } catch (e) { }
        if (!res.ok) {
            var detail = (data && (data.detail || data.message)) || ('HTTP ' + res.status);
            var err = new Error(detail);
            err.status = res.status;
            err.data = data;
            throw err;
        }
        return data;
    }

    var api = {
        getToken: getToken,
        setToken: setToken,

        // Auth
        register: (b) => request('POST', '/auth/register', b),
        login: (b) => request('POST', '/auth/login', b),
        me: () => request('GET', '/auth/me'),

        // Events
        listEvents: (params) => {
            var qs = new URLSearchParams(params || {}).toString();
            return request('GET', '/events' + (qs ? '?' + qs : ''));
        },
        getEvent: (id) => request('GET', '/events/' + id),
        eventTickets: (id) => request('GET', '/events/' + id + '/tickets'),

        // Favourites
        favourites: () => request('GET', '/favourites'),
        toggleFavourite: (eventId, visitorId) =>
            request('POST', '/favourites/' + eventId + '/toggle?visitor_id=' + visitorId),

        // Tickets
        purchase: (b) => request('POST', '/tickets/purchase', b),
        myTickets: () => request('GET', '/tickets/mine'),

        // Contact (FormSubmit)
        async contact(payload) {
            var res = await fetch(
                'https://formsubmit.co/ajax/Pheventz001@gmail.com',
                {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
                    body: JSON.stringify(payload),
                }
            );
            if (!res.ok) throw new Error('Contact failed');
            return res.json();
        },
    };

    global.API = api;
})(window);