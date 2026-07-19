// theme.js
// Small utility for the dark/light toggle + mobile sidebar toggle.
// Kept dead simple -- no need for a framework for two buttons.

(function () {
    const root = document.documentElement;
    const themeToggleBtn = document.getElementById("themeToggle");
    const sidebarToggleBtn = document.getElementById("sidebarToggle");
    const sidebar = document.getElementById("sidebar");

    // restore saved theme preference
    const savedTheme = localStorage.getItem("retailiq-theme");
    if (savedTheme === "dark") {
        root.setAttribute("data-theme", "dark");
        updateThemeIcon(true);
    }

    if (themeToggleBtn) {
        themeToggleBtn.addEventListener("click", function () {
            const isDark = root.getAttribute("data-theme") === "dark";
            if (isDark) {
                root.removeAttribute("data-theme");
                localStorage.setItem("retailiq-theme", "light");
                updateThemeIcon(false);
            } else {
                root.setAttribute("data-theme", "dark");
                localStorage.setItem("retailiq-theme", "dark");
                updateThemeIcon(true);
            }
        });
    }

    function updateThemeIcon(isDark) {
        if (!themeToggleBtn) return;
        const icon = themeToggleBtn.querySelector("i");
        if (icon) {
            icon.className = isDark ? "fa-solid fa-sun" : "fa-solid fa-moon";
        }
    }

    if (sidebarToggleBtn && sidebar) {
        sidebarToggleBtn.addEventListener("click", function () {
            sidebar.classList.toggle("open");
        });
    }
})();
