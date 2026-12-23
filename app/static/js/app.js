(function () {
  // Notification dropdown toggle
  const notifBtn = document.getElementById("notif-btn");
  const notifPanel = document.getElementById("notif-panel");
  if (notifBtn && notifPanel) {
    notifBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      const isHidden = notifPanel.hasAttribute("hidden");
      if (isHidden) {
        notifPanel.removeAttribute("hidden");
        notifBtn.setAttribute("aria-expanded", "true");
      } else {
        notifPanel.setAttribute("hidden", "");
        notifBtn.setAttribute("aria-expanded", "false");
      }
    });

    document.addEventListener("click", (e) => {
      if (!notifPanel.contains(e.target) && !notifBtn.contains(e.target)) {
        notifPanel.setAttribute("hidden", "");
        notifBtn.setAttribute("aria-expanded", "false");
      }
    });
  }

  // Mark all notifications read via API
  const markReadBtn = document.getElementById("mark-all-read-btn");
  if (markReadBtn) {
    markReadBtn.addEventListener("click", async () => {
      try {
        const res = await fetch("/api/notifications/read-all", { method: "POST" });
        if (res.ok) {
          const badge = document.getElementById("notif-badge");
          if (badge) badge.setAttribute("hidden", "");
          showToast("Semua notifikasi ditandai sudah dibaca.", "success");
        }
      } catch (err) {
        console.error(err);
      }
    });
  }

  // Mobile menu toggle
  const mobileMenuBtn = document.getElementById("mobile-menu-btn");
  const mobileMenu = document.getElementById("mobile-menu");
  if (mobileMenuBtn && mobileMenu) {
    mobileMenuBtn.addEventListener("click", () => {
      const isHidden = mobileMenu.hasAttribute("hidden");
      if (isHidden) {
        mobileMenu.removeAttribute("hidden");
        mobileMenuBtn.setAttribute("aria-expanded", "true");
      } else {
        mobileMenu.setAttribute("hidden", "");
        mobileMenuBtn.setAttribute("aria-expanded", "false");
      }
    });
  }

  // Service filter tabs
  const tabs = document.querySelectorAll(".filter-tab");
  const cards = document.querySelectorAll(".service-card");
  if (tabs.length && cards.length) {
    tabs.forEach((tab) => {
      tab.addEventListener("click", () => {
        const filter = tab.getAttribute("data-filter");
        tabs.forEach((t) => {
          t.setAttribute("aria-selected", "false");
          t.classList.remove("bg-light-primary", "text-light-on-primary");
          t.classList.add("text-light-on-surface-variant");
        });
        tab.setAttribute("aria-selected", "true");
        tab.classList.add("bg-light-primary", "text-light-on-primary");
        tab.classList.remove("text-light-on-surface-variant");

        cards.forEach((card) => {
          const cat = card.getAttribute("data-category");
          if (filter === "all" || cat === filter) {
            card.removeAttribute("hidden");
            card.classList.remove("animate-reveal");
            void card.offsetWidth;
            card.classList.add("animate-reveal");
          } else {
            card.setAttribute("hidden", "");
          }
        });
      });
    });
  }

  // Auto-dismiss flash toasts
  document.querySelectorAll("[data-toast-auto]").forEach((el) => {
    setTimeout(() => {
      el.style.opacity = "0";
      el.style.transform = "translateY(8px)";
      setTimeout(() => el.remove(), 220);
    }, 4500);
  });
})();

function showToast(message, type = "info") {
  const container = document.getElementById("toast-container");
  if (!container) return;
  const palette = {
    success: "bg-light-success-container text-light-on-success-container border-light-success/30",
    error: "bg-light-error-container text-light-on-error-container border-light-error/30",
    warning: "bg-light-warning-container text-light-on-warning-container border-light-warning/30",
    info: "bg-light-royal-container text-light-on-royal-container border-light-primary/30",
  };
  const iconMap = {
    success: "check_circle",
    error: "error",
    warning: "warning",
    info: "info",
  };
  const div = document.createElement("div");
  div.className = `toast-item pointer-events-auto flex items-center gap-2.5 px-4 py-3 rounded-xl border shadow-lg ${palette[type] || palette.info}`;
  div.innerHTML = `
    <span class="material-symbols-outlined text-title-lg">${iconMap[type] || "info"}</span>
    <span class="font-label text-label-lg flex-1">${message}</span>
    <button type="button" onclick="this.parentElement.remove()" class="opacity-70 hover:opacity-100">
      <span class="material-symbols-outlined text-body-md">close</span>
    </button>
  `;
  container.appendChild(div);
  setTimeout(() => {
    if (div.parentElement) div.remove();
  }, 4500);
}

function openModal(id) {
  const modal = document.getElementById(id);
  if (modal) modal.removeAttribute("hidden");
}

function closeModal(id) {
  const modal = document.getElementById(id);
  if (modal) modal.setAttribute("hidden", "");
}
