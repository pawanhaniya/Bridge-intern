/**
 * BRIDGE - Clean & Fast UI Interaction Engine
 */

(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', () => {
    initScrollReveal();
    initMobileNav();
    initLiveSearchAndFilters();
    initApplyButtons();
  });

  /* 1. Smooth, subtle entrance reveal */
  function initScrollReveal() {
    const revealElements = document.querySelectorAll('.reveal-3d');
    if (!revealElements.length) return;

    if ('IntersectionObserver' in window) {
      const observer = new IntersectionObserver((entries, obs) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('revealed');
            obs.unobserve(entry.target);
          }
        });
      }, { threshold: 0.05 });

      revealElements.forEach((el) => observer.observe(el));
    } else {
      revealElements.forEach((el) => el.classList.add('revealed'));
    }
  }

  /* 2. Responsive Mobile Navigation */
  function initMobileNav() {
    const toggle = document.querySelector('.mobile-menu-toggle');
    const links = document.querySelector('.nav-links');

    if (toggle && links) {
      toggle.addEventListener('click', () => {
        links.classList.toggle('open');
      });
    }
  }

  /* 3. Live Dashboard Search & Category Filtering */
  function initLiveSearchAndFilters() {
    const searchInput = document.getElementById('searchInput');
    const filterChips = document.querySelectorAll('.chip[data-category]');
    const cards = document.querySelectorAll('.dashboard .card, .dashboard .internship-card');
    const emptyState = document.getElementById('noResultsState');

    let currentCategory = 'All';
    let searchQuery = '';

    function filterCards() {
      let visibleCount = 0;

      cards.forEach((card) => {
        const category = card.getAttribute('data-category') || '';
        const cardText = card.textContent.toLowerCase();

        const matchesCategory = currentCategory === 'All' || category.toLowerCase() === currentCategory.toLowerCase();
        const matchesSearch = !searchQuery || cardText.includes(searchQuery);

        if (matchesCategory && matchesSearch) {
          card.style.display = 'flex';
          visibleCount++;
        } else {
          card.style.display = 'none';
        }
      });

      if (emptyState) {
        emptyState.style.display = visibleCount === 0 ? 'block' : 'none';
      }
    }

    filterChips.forEach((chip) => {
      chip.addEventListener('click', function () {
        filterChips.forEach((c) => c.classList.remove('active'));
        this.classList.add('active');
        currentCategory = this.getAttribute('data-category');
        filterCards();
      });
    });

    if (searchInput) {
      searchInput.addEventListener('input', function (e) {
        searchQuery = e.target.value.trim().toLowerCase();
        filterCards();
      });
    }

    window.filterCategory = function (category) {
      currentCategory = category;
      filterChips.forEach((c) => {
        if (c.getAttribute('data-category') === category) {
          c.classList.add('active');
        } else {
          c.classList.remove('active');
        }
      });
      filterCards();
    };
  }

  /* 4. Apply Buttons & Toast Notifications */
  function initApplyButtons() {
    document.addEventListener('click', (e) => {
      const applyBtn = e.target.closest('.apply-btn');
      if (applyBtn && !applyBtn.disabled) {
        const card = applyBtn.closest('.card, .internship-card');
        const title = card ? card.querySelector('h2, h3')?.textContent : 'Internship';
        showGlassToast('Application Submitted! ✓', `You applied for ${title}. Recruiter notified.`);
      }
    });
  }

  /* 5. Clean Notification Toast Engine */
  window.showGlassToast = function (title, message) {
    let container = document.querySelector('.glass-toast-container');
    if (!container) {
      container = document.createElement('div');
      container.className = 'glass-toast-container';
      document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = 'glass-toast';
    toast.innerHTML = `
      <div style="width: 32px; height: 32px; border-radius: 50%; background: #4f46e5; color: white; display: flex; align-items: center; justify-content: center; font-size: 15px; font-weight: bold; flex-shrink: 0;">✓</div>
      <div>
        <div style="font-weight: 700; font-size: 13px; color: #0f172a;">${title}</div>
        <div style="font-size: 12px; color: #64748b; margin-top: 2px;">${message}</div>
      </div>
    `;

    container.appendChild(toast);

    requestAnimationFrame(() => {
      toast.classList.add('show');
    });

    setTimeout(() => {
      toast.classList.remove('show');
      setTimeout(() => toast.remove(), 300);
    }, 4000);
  };
})();
