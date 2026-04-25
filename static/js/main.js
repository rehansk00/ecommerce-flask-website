/* ═══════════════════════════════════════════════════════
   NexaGadget E-Commerce — Main JavaScript
   ═══════════════════════════════════════════════════════ */

'use strict';

/* ── Theme: apply saved preference immediately ───────────── */
(function () {
    const theme = localStorage.getItem('lumiere-theme') || 'light';
    document.documentElement.setAttribute('data-theme', theme);
})();

/* ── Navbar Scroll Effect ───────────────────────────────── */
const navbar = document.getElementById('navbar');
if (navbar) {
    const onScroll = () => {
        navbar.classList.toggle('scrolled', window.scrollY > 20);
    };
    window.addEventListener('scroll', onScroll, { passive: true });
}

/* ── Mobile Menu ────────────────────────────────────────── */
const mobileMenuBtn = document.getElementById('mobileMenuBtn');
const navLinks = document.getElementById('navLinks');
if (mobileMenuBtn && navLinks) {
    mobileMenuBtn.addEventListener('click', () => {
        navLinks.classList.toggle('mobile-open');
        mobileMenuBtn.classList.toggle('open');
    });
}

/* ── Search Dropdown ────────────────────────────────────── */
const searchToggle = document.getElementById('searchToggle');
const searchDropdown = document.getElementById('searchDropdown');
const searchInput = document.getElementById('searchInput');
if (searchToggle && searchDropdown) {
    searchToggle.addEventListener('click', (e) => {
        e.stopPropagation();
        const isOpen = searchDropdown.classList.toggle('open');
        if (isOpen && searchInput) searchInput.focus();
    });
    document.addEventListener('click', () => {
        searchDropdown.classList.remove('open');
    });
    searchDropdown.addEventListener('click', e => e.stopPropagation());
}

/* ── User Dropdown ──────────────────────────────────────── */
const userMenuToggle = document.getElementById('userMenuToggle');
const userDropdown = document.getElementById('userDropdown');
if (userMenuToggle && userDropdown) {
    userMenuToggle.addEventListener('click', (e) => {
        e.stopPropagation();
        userDropdown.classList.toggle('open');
        searchDropdown?.classList.remove('open');
    });
    document.addEventListener('click', () => {
        userDropdown.classList.remove('open');
    });
}

/* ── Theme Switcher ──────────────────────────────────────── */
const themeToggle = document.getElementById('themeToggle');
const themeDropdown = document.getElementById('themeDropdown');
if (themeToggle && themeDropdown) {
    themeToggle.addEventListener('click', (e) => {
        e.stopPropagation();
        themeDropdown.classList.toggle('open');
        themeToggle.setAttribute('aria-expanded', themeDropdown.classList.contains('open'));
        searchDropdown?.classList.remove('open');
        userDropdown?.classList.remove('open');
    });
    document.addEventListener('click', () => {
        themeDropdown.classList.remove('open');
        themeToggle.setAttribute('aria-expanded', 'false');
    });
    themeDropdown.querySelectorAll('.theme-option').forEach(btn => {
        btn.addEventListener('click', () => {
            const theme = btn.getAttribute('data-theme');
            document.documentElement.setAttribute('data-theme', theme);
            localStorage.setItem('lumiere-theme', theme);
            themeDropdown.querySelectorAll('.theme-option').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            themeDropdown.classList.remove('open');
            themeToggle.setAttribute('aria-expanded', 'false');
        });
    });
    // Mark current theme in dropdown on load
    const current = document.documentElement.getAttribute('data-theme') || 'light';
    themeDropdown.querySelectorAll('.theme-option').forEach(b => {
        if (b.getAttribute('data-theme') === current) b.classList.add('active');
    });
}

/* ── Toast Notification System ─────────────────────────── */
const toastContainer = document.getElementById('toast-container');

function showToast(message, type = 'info', duration = 4000) {
    if (!toastContainer) return;

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <div class="toast-dot"></div>
        <span>${escapeHtml(message)}</span>
        <button class="toast-close" aria-label="Close">&times;</button>
    `;

    const closeBtn = toast.querySelector('.toast-close');
    const removeToast = () => {
        toast.classList.add('removing');
        toast.addEventListener('animationend', () => toast.remove(), { once: true });
    };
    closeBtn.addEventListener('click', removeToast);
    toastContainer.appendChild(toast);
    setTimeout(removeToast, duration);
}

function escapeHtml(str) {
    const div = document.createElement('div');
    div.appendChild(document.createTextNode(str));
    return div.innerHTML;
}

// Show flash messages as toasts
(function() {
    const flashDataEl = document.getElementById('flashData');
    if (flashDataEl && flashDataEl.textContent) {
        try {
            const messages = JSON.parse(flashDataEl.textContent);
            messages.forEach(([type, msg]) => {
                // Map Flask categories to toast types
                const typeMap = { success: 'success', error: 'error', danger: 'error', info: 'info', warning: 'info' };
                showToast(msg, typeMap[type] || 'info');
            });
        } catch (e) {
            console.error('Failed to parse flash messages:', e);
        }
    }
})();

/* ── Add to Cart AJAX enhancement ──────────────────────── */
document.querySelectorAll('.quick-add-form').forEach(form => {
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const btn = form.querySelector('button[type="submit"]');
        const originalText = btn.textContent;
        btn.disabled = true;
        btn.innerHTML = '<div class="spinner"></div>';

        try {
            const fd = new FormData(form);
            const res = await fetch('/api/cart/add', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    product_id: parseInt(fd.get('product_id')),
                    quantity: parseInt(fd.get('quantity')) || 1
                })
            });
            const data = await res.json();

            if (data.success) {
                showToast('Added to cart!', 'success');
                // Update cart badge
                const badges = document.querySelectorAll('.cart-badge');
                badges.forEach(b => { b.textContent = data.cart_count; });
                if (data.cart_count > 0 && !badges.length) {
                    const cartBtn = document.querySelector('.cart-btn');
                    if (cartBtn) {
                        const badge = document.createElement('span');
                        badge.className = 'cart-badge';
                        badge.textContent = data.cart_count;
                        cartBtn.appendChild(badge);
                    }
                }
            } else {
                // Fallback to regular form submit
                form.submit();
            }
        } catch {
            form.submit();
        } finally {
            btn.disabled = false;
            btn.textContent = originalText;
        }
    });
});

/* ── Loading Button State ───────────────────────────────── */
const placeOrderBtn = document.querySelector('.place-order-btn');
if (placeOrderBtn) {
    placeOrderBtn.closest('form')?.addEventListener('submit', () => {
        placeOrderBtn.disabled = true;
        placeOrderBtn.innerHTML = '<div class="spinner" style="border-color:rgba(255,255,255,.3);border-top-color:#fff"></div> Processing...';
    });
}

/* ── Scroll Reveal ──────────────────────────────────────── */
if ('IntersectionObserver' in window) {
    const revealObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.opacity = '1';
                entry.target.style.transform = 'translateY(0)';
                revealObserver.unobserve(entry.target);
            }
        });
    }, { threshold: 0.1, rootMargin: '0px 0px -40px 0px' });

    document.querySelectorAll('.product-card, .stat-card, .prop-item, .order-card').forEach((el, i) => {
        el.style.opacity = '0';
        el.style.transform = 'translateY(20px)';
        el.style.transition = `opacity 0.5s ease ${i * 0.05}s, transform 0.5s ease ${i * 0.05}s`;
        revealObserver.observe(el);
    });
}
