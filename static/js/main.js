/**
 * C2 University — main.js
 * Pure vanilla JS. No frameworks.
 */

(function () {
  'use strict';

  // ────────────────────────────────────────
  // 1. SIDEBAR TOGGLE (mobile)
  // ────────────────────────────────────────
  const sidebar  = document.getElementById('sidebar');
  const hamburger = document.getElementById('hamburger');
  const overlay  = document.getElementById('sidebar-overlay');
  const collapseBtn = document.getElementById('sidebar-collapse-btn');
  const collapsedKey = 'c2-sidebar-collapsed';

  function syncDesktopSidebarState() {
    if (window.innerWidth <= 980) {
      document.body.classList.remove('sidebar-collapsed');
      return;
    }

    const isCollapsed = window.localStorage.getItem(collapsedKey) === '1';
    document.body.classList.toggle('sidebar-collapsed', isCollapsed);
  }

  function openSidebar() {
    sidebar?.classList.add('is-open');
    overlay?.classList.add('is-open');
    document.body.style.overflow = 'hidden';
  }

  function closeSidebar() {
    sidebar?.classList.remove('is-open');
    overlay?.classList.remove('is-open');
    document.body.style.overflow = '';
  }

  hamburger?.addEventListener('click', () => {
    if (sidebar?.classList.contains('is-open')) {
      closeSidebar();
      return;
    }
    openSidebar();
  });
  overlay?.addEventListener('click', closeSidebar);
  collapseBtn?.addEventListener('click', () => {
    const nextState = !document.body.classList.contains('sidebar-collapsed');
    document.body.classList.toggle('sidebar-collapsed', nextState);
    window.localStorage.setItem(collapsedKey, nextState ? '1' : '0');
  });
  document.querySelectorAll('.sidebar-nav-item, .sidebar-user-logout').forEach((link) => {
    link.addEventListener('click', () => {
      if (window.innerWidth <= 980) closeSidebar();
    });
  });
  syncDesktopSidebarState();
  window.addEventListener('resize', syncDesktopSidebarState);

  // Close on Escape
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeSidebar();
  });

  // ────────────────────────────────────────
  // 2. AUTO-DISMISS ALERTS
  // ────────────────────────────────────────
  document.querySelectorAll('.alert').forEach(alert => {
    setTimeout(() => {
      alert.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
      alert.style.opacity = '0';
      alert.style.transform = 'translateY(-6px)';
      setTimeout(() => alert.remove(), 400);
    }, 5000);
  });

  // ────────────────────────────────────────
  // 3. ACTIVE SIDEBAR LINK (fallback)
  // ────────────────────────────────────────
  const currentPath = window.location.pathname;
  document.querySelectorAll('.sidebar-nav-item').forEach(link => {
    if (link.getAttribute('href') === currentPath) {
      link.classList.add('active');
    }
  });

  // ────────────────────────────────────────
  // 4. AUTO-STYLE DJANGO FORM INPUTS
  //    (adds .form-control class to any bare
  //     <input>, <select>, <textarea> that
  //     Django renders without CSS classes)
  // ────────────────────────────────────────
  document.querySelectorAll(
    'input:not([type="hidden"]):not([type="submit"]):not([type="button"]):not(.form-control), ' +
    'select:not(.form-control), ' +
    'textarea:not(.form-control)'
  ).forEach(el => {
    el.classList.add('form-control');
  });

  // ────────────────────────────────────────
  // 5. TABLE ROW CLICK → HIGHLIGHT
  // ────────────────────────────────────────
  document.querySelectorAll('.data-table tbody tr[data-href]').forEach(row => {
    row.style.cursor = 'pointer';
    row.addEventListener('click', () => {
      window.location.href = row.dataset.href;
    });
  });

  // ────────────────────────────────────────
  // 6. CONFIRM DANGEROUS ACTIONS
  // ────────────────────────────────────────
  document.querySelectorAll('[data-confirm]').forEach(el => {
    el.addEventListener('click', (e) => {
      if (!confirm(el.dataset.confirm || 'Ishonchingiz komilmi?')) {
        e.preventDefault();
      }
    });
  });

})();
