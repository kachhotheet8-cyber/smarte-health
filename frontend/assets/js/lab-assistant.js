// Lab Assistant dashboard behavior: mobile menu + synchronized theme.
const themeButton = document.getElementById("themeBtn");
const menuButton = document.getElementById("menuBtn");
const sidebar = document.getElementById("labSidebar");

const savedTheme = localStorage.getItem("smartEhealthTheme") || localStorage.getItem("theme") || "light";
if (savedTheme === "dark") document.body.classList.add("dark");

if (themeButton) {
    themeButton.addEventListener("click", function () {
        const isDark = !document.body.classList.contains("dark");
        document.body.classList.toggle("dark", isDark);
        localStorage.setItem("smartEhealthTheme", isDark ? "dark" : "light");
        localStorage.setItem("theme", isDark ? "dark" : "light");
    });
}

if (menuButton && sidebar) {
    menuButton.addEventListener("click", function () {
        sidebar.classList.toggle("open");
    });
}

document.querySelectorAll(".lab-link").forEach(function (link) {
    link.addEventListener("click", function () {
        if (window.innerWidth <= 850 && sidebar) sidebar.classList.remove("open");
    });
});
