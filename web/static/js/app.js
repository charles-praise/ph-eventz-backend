/* ── PH EVENTZ — UI behaviour ──────────────────────────── */
(function () {
    'use strict';

    var VISITOR_KEY = 'ph-eventz-visitor-id';
    var FAVS_KEY = 'ph-eventz-favourites';

    function visitorId() {
        var id = localStorage.getItem(VISITOR_KEY);
        if (!id) {
            id = crypto.randomUUID ? crypto.randomUUID() : String(Date.now());
            localStorage.setItem(VISITOR_KEY, id);
        }
        return id;
    }

    function debounce(fn, wait) {
        var t;
        return function () {
            var c = this, a = arguments;
            clearTimeout(t);
            t = setTimeout(function () { fn.apply(c, a); }, wait);
        };
    }

    // ── Dark mode ─────────────────────────────────────────
    function initDarkMode() {
        var root = document.documentElement;
        document.querySelectorAll('[data-action="toggle-dark"]').forEach(function (b) {
            b.addEventListener('click', function () {
                var isDark = root.classList.toggle('dark');
                localStorage.setItem('ph-eventz-dark', String(isDark));
                updateDarkIcons();
            });
        });
        updateDarkIcons();
    }
    function updateDarkIcons() {
        var isDark = document.documentElement.classList.contains('dark');
        document.querySelectorAll('.dark-icon').forEach(function (el) {
            el.textContent = isDark ? '☀' : '🌙';
        });
    }

    // ── Live ticker pause-on-hover ────────────────────────
    function initLiveTicker() {
        var track = document.querySelector('.live-ticker-inner');
        if (!track) return;
        var row = track.closest('.live-marquee');
        if (!row) return;
        row.addEventListener('mouseenter', function () {
            track.style.animationPlayState = 'paused';
        });
        row.addEventListener('mouseleave', function () {
            track.style.animationPlayState = 'running';
        });
    }

    // ── Mobile menu ───────────────────────────────────────
    function initMobileMenu() {
        var menu = document.getElementById('mobileMenu');
        document.querySelectorAll('[data-action="toggle-mobile-nav"]').forEach(function (b) {
            b.addEventListener('click', function () {
                if (menu) menu.classList.toggle('open');
            });
        });
    }

    // ── Header dropdowns ──────────────────────────────────
    function initDropdowns() {
        document.querySelectorAll('.has-dropdown').forEach(function (li) {
            li.addEventListener('mouseenter', function () { li.classList.add('open'); });
            li.addEventListener('mouseleave', function () { li.classList.remove('open'); });
        });
    }

    // ── Onboarding ────────────────────────────────────────
    function initOnboarding() {
        var el = document.getElementById('onboarding');
        if (!el) return;
        if (localStorage.getItem('ph-eventz-onboarding-complete') === 'true') return;
        el.hidden = false;
        var slide = 0;
        var slides = el.querySelectorAll('.onboarding-slide');
        var dots = el.querySelectorAll('[data-dot]');

        function render() {
            slides.forEach(function (s, i) { s.classList.toggle('active', i === slide); });
            dots.forEach(function (d, i) { d.classList.toggle('active', i === slide); });
        }
        render();

        var nextBtn = el.querySelector('[data-onboarding-next]');
        var skipBtn = el.querySelector('[data-onboarding-skip]');
        if (nextBtn) nextBtn.addEventListener('click', function () {
            if (slide < slides.length - 1) { slide++; render(); }
            else finish();
        });
        if (skipBtn) skipBtn.addEventListener('click', finish);

        function finish() {
            localStorage.setItem('ph-eventz-onboarding-complete', 'true');
            el.hidden = true;
        }
    }

    // ── Favourites ────────────────────────────────────────
    function localFavs() {
        try { return JSON.parse(localStorage.getItem(FAVS_KEY) || '[]'); }
        catch (e) { return []; }
    }
    function setFavs(list) {
        localStorage.setItem(FAVS_KEY, JSON.stringify(list));
    }
    function isFav(id) { return localFavs().indexOf(id) !== -1; }

    function updateSaveUI(id, saved, count) {
        document.querySelectorAll('[data-save-event="' + id + '"]').forEach(function (b) {
            b.classList.toggle('saved', saved);
            b.setAttribute('aria-pressed', saved ? 'true' : 'false');
            var icon = b.querySelector('.save-icon');
            if (icon) icon.textContent = saved ? '♥' : '♡';
            if (count !== undefined) {
                var c = b.querySelector('.save-count');
                if (c) {
                    c.textContent = String(count);
                    c.style.display = count > 0 ? '' : 'none';
                }
            }
        });
    }

    async function initFavourites() {
        document.querySelectorAll('[data-save-event]').forEach(function (b) {
            var id = b.getAttribute('data-save-event');
            updateSaveUI(id, isFav(id));
            b.addEventListener('click', async function (e) {
                e.preventDefault();
                e.stopPropagation();
                var list = localFavs();
                var i = list.indexOf(id);
                if (i === -1) list.push(id);
                else list.splice(i, 1);
                setFavs(list);
                updateSaveUI(id, i === -1);
                try {
                    var res = await API.toggleFavourite(id, visitorId());
                    if (res && typeof res.count === 'number') updateSaveUI(id, res.saved, res.count);
                } catch (err) { /* offline */ }
            });
        });

        try {
            var rows = await API.favourites();
            var counts = {};
            rows.forEach(function (r) { counts[r.event_id] = (counts[r.event_id] || 0) + 1; });
            Object.keys(counts).forEach(function (id) { updateSaveUI(id, isFav(id), counts[id]); });
        } catch (e) { /* ignore */ }
    }

    // ── Saved page ────────────────────────────────────────
    function initSavedPage() {
        var grid = document.getElementById('savedGrid');
        if (!grid) return;
        var empty = document.getElementById('savedEmpty');
        var list = localFavs();
        var any = false;
        grid.querySelectorAll('[data-saved-item]').forEach(function (w) {
            var id = w.getAttribute('data-saved-item');
            var show = list.indexOf(id) !== -1;
            w.hidden = !show;
            if (show) any = true;
        });
        if (empty) empty.hidden = any;
        if (grid) grid.hidden = !any;
    }

    // ── Events page filters ───────────────────────────────
    function initEventsFilters() {
        var grid = document.getElementById('eventGrid');
        if (!grid) return;
        var search = document.getElementById('eventSearch');
        var freeOnly = document.getElementById('freeOnly');
        var pills = document.querySelectorAll('#categoryPills .pill');
        var count = document.getElementById('resultCount');
        var emptyState = document.getElementById('emptyState');
        var cards = Array.from(grid.querySelectorAll('.event-card'));

        var params = new URLSearchParams(window.location.search);
        var initialQ = params.get('q') || '';
        var initialCat = params.get('category') || 'All';
        if (search) search.value = initialQ;
        pills.forEach(function (p) {
            p.classList.toggle('active', p.getAttribute('data-category') === initialCat);
        });

        function apply() {
            var q = (search ? search.value : '').trim().toLowerCase();
            var cat = 'All';
            pills.forEach(function (p) { if (p.classList.contains('active')) cat = p.getAttribute('data-category'); });
            var free = freeOnly ? freeOnly.checked : false;
            var visible = 0;
            cards.forEach(function (c) {
                var cCat = c.getAttribute('data-category');
                var title = c.getAttribute('data-title');
                var venue = c.getAttribute('data-venue');
                var priceEl = c.querySelector('.price-badge');
                var isFree = priceEl && priceEl.classList.contains('price-free');
                var ok = (!q || title.indexOf(q) !== -1 || venue.indexOf(q) !== -1)
                    && (cat === 'All' || cCat === cat)
                    && (!free || isFree);
                c.style.display = ok ? '' : 'none';
                if (ok) visible++;
            });
            if (count) count.textContent = visible + ' events found';
            if (emptyState) emptyState.hidden = visible !== 0;
        }

        if (search) search.addEventListener('input', debounce(apply, 200));
        if (freeOnly) freeOnly.addEventListener('change', apply);
        pills.forEach(function (p) {
            p.addEventListener('click', function () {
                pills.forEach(function (x) { x.classList.remove('active'); });
                p.classList.add('active');
                apply();
            });
        });
        apply();
    }

    // ── Buy ticket ────────────────────────────────────────
    function initBuyTicket() {
        document.querySelectorAll('[data-buy-ticket]').forEach(function (b) {
            b.addEventListener('click', async function () {
                var eventId = b.getAttribute('data-buy-ticket');
                var email = prompt('Enter your email for booking confirmation:');
                if (!email) return;
                try {
                    var res = await API.purchase({
                        event_id: eventId, ticket_type_id: null,
                        quantity: 1, buyer_email: email,
                    });
                    alert('Booking confirmed! Reference: ' + res.booking_reference);
                } catch (err) {
                    alert('Purchase failed: ' + err.message);
                }
            });
        });
    }

    // ── Share ─────────────────────────────────────────────
    function initShare() {
        document.querySelectorAll('[data-share-event]').forEach(function (b) {
            b.addEventListener('click', function () {
                var url = window.location.href;
                if (navigator.share) navigator.share({ title: document.title, url: url }).catch(function () { });
                else if (navigator.clipboard) navigator.clipboard.writeText(url).then(function () { alert('Link copied!'); });
            });
        });
    }

    // ── Auth (no-op if no form on the page) ───────────────
    function initAuth() {
        var form = document.getElementById('authForm');
        if (!form) return;
        var mode = 'sign-in';
        var title = document.getElementById('authTitle');
        var submit = document.getElementById('authSubmit');
        var toggle = document.getElementById('toggleAuthMode');
        var err = document.getElementById('authError');
        var ok = document.getElementById('authSuccess');
        var anon = document.getElementById('authAnon');
        var user = document.getElementById('authUser');

        function setMode(m) {
            mode = m;
            if (title) title.textContent = mode === 'sign-in' ? 'Sign in' : 'Create your account';
            if (submit) submit.textContent = mode === 'sign-in' ? 'Sign In' : 'Create Account';
            if (toggle) toggle.textContent = mode === 'sign-in' ? 'New? Create an account' : 'Have an account? Sign in';
            if (err) err.hidden = true;
            if (ok) ok.hidden = true;
        }

        if (toggle) toggle.addEventListener('click', function () { setMode(mode === 'sign-in' ? 'sign-up' : 'sign-in'); });

        function renderUser(u) {
            if (!u) { if (anon) anon.hidden = false; if (user) user.hidden = true; return; }
            if (anon) anon.hidden = true; if (user) user.hidden = false;
            var name = u.display_name || u.email.split('@')[0];
            var n = document.getElementById('userName');
            var e = document.getElementById('userEmail');
            var i = document.getElementById('userInitial');
            if (n) n.textContent = name;
            if (e) e.textContent = u.email;
            if (i) i.textContent = name[0].toUpperCase();
        }

        form.addEventListener('submit', async function (e) {
            e.preventDefault();
            if (err) err.hidden = true;
            if (ok) ok.hidden = true;
            var fd = new FormData(form);
            try {
                if (mode === 'sign-in') {
                    var res = await API.login({ email: fd.get('email'), password: fd.get('password') });
                    API.setToken(res.access_token);
                    renderUser(res.user);
                } else {
                    var res2 = await API.register({
                        email: fd.get('email'), password: fd.get('password'),
                        display_name: fd.get('display_name') || '',
                    });
                    API.setToken(res2.access_token);
                    renderUser(res2.user);
                }
            } catch (e) {
                if (err) { err.textContent = e.message; err.hidden = false; }
            }
        });

        var signOut = document.getElementById('signOutBtn');
        if (signOut) signOut.addEventListener('click', function () {
            API.setToken(null);
            renderUser(null);
        });

        if (API.getToken()) {
            API.me().then(renderUser).catch(function () { renderUser(null); });
        }

        setMode('sign-in');
    }

    // ── Contact form ──────────────────────────────────────
    function initContactForm() {
        var form = document.getElementById('contactForm');
        if (!form) return;

        var submitBtn = document.getElementById('contactSubmit');
        var btnText = document.getElementById('contactBtnText');
        var originalText = btnText ? btnText.textContent : 'Send message';
        var successEl = document.getElementById('contactSuccess');
        var errorEl = document.getElementById('contactError');

        form.addEventListener('submit', async function (e) {
            e.preventDefault();

            if (submitBtn) submitBtn.disabled = true;
            if (btnText) btnText.textContent = 'Sending…';
            if (successEl) successEl.hidden = true;
            if (errorEl) errorEl.hidden = true;

            var fd = new FormData(form);
            var payload = {};
            fd.forEach(function (v, k) { payload[k] = v; });

            try {
                await API.contact(payload);
                form.reset();
                if (successEl) successEl.hidden = false;
            } catch (err) {
                if (errorEl) errorEl.hidden = false;
            } finally {
                if (submitBtn) submitBtn.disabled = false;
                if (btnText) btnText.textContent = originalText;
            }
        });
    }

    // ── Newsletter ────────────────────────────────────────
    function initNewsletter() {
        document.querySelectorAll('[data-newsletter]').forEach(function (f) {
            f.addEventListener('submit', function (e) {
                e.preventDefault();
                var input = f.querySelector('input');
                if (input) input.value = '';
                alert('Thanks for subscribing!');
            });
        });
    }

    // ── Snowfall ──────────────────────────────────────────
    function initSnowfall() {
        if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
        if (window.innerWidth < 480) return;
        if (document.querySelector('.snow-layer')) return;

        var layer = document.createElement('div');
        layer.className = 'snow-layer';
        layer.setAttribute('aria-hidden', 'true');
        document.body.appendChild(layer);

        var isMobile = window.innerWidth < 768;
        var count = isMobile ? 25 : 55;

        for (var i = 0; i < count; i++) {
            var flake = document.createElement('span');
            flake.className = 'snow-flake';
            var size = 3 + Math.random() * 5;
            var left = Math.random() * 100;
            var duration = 9 + Math.random() * 11;
            var delay = -Math.random() * 20;
            var drift = (Math.random() - 0.5) * 80;
            var opacity = 0.55 + Math.random() * 0.45;

            flake.style.cssText = [
                'width:' + size + 'px',
                'height:' + size + 'px',
                'left:' + left + '%',
                'opacity:' + opacity,
                'animation-duration:' + duration + 's',
                'animation-delay:' + delay + 's',
                '--drift:' + drift + 'px'
            ].join(';');

            layer.appendChild(flake);
        }
    }

    // ── Boot ──────────────────────────────────────────────
    document.addEventListener('DOMContentLoaded', function () {
        initSnowfall();
        initDarkMode();
        initLiveTicker();
        initMobileMenu();
        initDropdowns();
        initOnboarding();
        initFavourites();
        initSavedPage();
        initEventsFilters();
        initBuyTicket();
        initShare();
        initAuth();
        initContactForm();
        initNewsletter();
    });
})();