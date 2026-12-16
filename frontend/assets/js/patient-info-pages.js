// Shared behavior for patient About, Services and Contact pages.
document.addEventListener("DOMContentLoaded", function () {
    const body = document.body;
    const themeButton = document.getElementById("themeBtn");
    const mobileButton = document.getElementById("patientMobileMenuBtn") || document.getElementById("mobileMenuBtn");
    const nav = document.getElementById("patientNavMenu") || document.getElementById("infoNav");

    const savedTheme = localStorage.getItem("theme") || "light";
    body.classList.toggle("dark", savedTheme === "dark");
    if (themeButton) themeButton.classList.toggle("dark", savedTheme === "dark");

    if (themeButton) {
        themeButton.addEventListener("click", function () {
            const isDark = !body.classList.contains("dark");
            body.classList.toggle("dark", isDark);
            themeButton.classList.toggle("dark", isDark);
            localStorage.setItem("theme", isDark ? "dark" : "light");
        });
    }

    if (mobileButton && nav) {
        mobileButton.addEventListener("click", function () {
            const isOpen = nav.classList.toggle("menu-open") || nav.classList.toggle("open");
            mobileButton.setAttribute("aria-expanded", isOpen ? "true" : "false");
            mobileButton.textContent = isOpen ? "✕ Close" : "☰ Menu";
        });
    }
});
