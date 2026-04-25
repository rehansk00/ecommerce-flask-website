/* ═══════════════════════════════════════════════════════
   Lumière Admin Panel — JavaScript
   ═══════════════════════════════════════════════════════ */

'use strict';

/* ── Sidebar Toggle (Mobile) ────────────────────────────── */
const sidebarToggle = document.getElementById('sidebarToggle');
const adminSidebar = document.getElementById('adminSidebar');

if (sidebarToggle && adminSidebar) {
    sidebarToggle.addEventListener('click', () => {
        adminSidebar.classList.toggle('open');
    });
    // Close sidebar when clicking outside
    document.addEventListener('click', (e) => {
        if (!adminSidebar.contains(e.target) && !sidebarToggle.contains(e.target)) {
            adminSidebar.classList.remove('open');
        }
    });
}

/* ── Confirm Deletes ────────────────────────────────────── */
document.querySelectorAll('[data-confirm]').forEach(el => {
    el.addEventListener('click', (e) => {
        if (!confirm(el.dataset.confirm)) e.preventDefault();
    });
});

/* ── Auto-dismiss alerts ────────────────────────────────── */
document.querySelectorAll('.admin-alert').forEach(alert => {
    setTimeout(() => {
        alert.style.transition = 'opacity 0.5s';
        alert.style.opacity = '0';
        setTimeout(() => alert.remove(), 500);
    }, 4000);
});
