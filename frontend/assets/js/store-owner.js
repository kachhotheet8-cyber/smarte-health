// store-owner.js
// Purpose: Handle theme switching and the mobile sidebar.

// ---------- Light / Dark mode ----------
const themeBtn = document.getElementById("themeBtn");

function applyStoreTheme() {
    const savedTheme = localStorage.getItem("theme");
    document.body.classList.toggle("dark-mode", savedTheme === "dark");
}

applyStoreTheme();

if (themeBtn) {
    themeBtn.addEventListener("click", function () {
        const darkMode = document.body.classList.toggle("dark-mode");
        localStorage.setItem("theme", darkMode ? "dark" : "light");
    });
}

// ---------- Mobile sidebar ----------
const menuBtn = document.getElementById("menuBtn");
const storeSidebar = document.getElementById("storeSidebar");

if (menuBtn && storeSidebar) {
    menuBtn.addEventListener("click", function () {
        storeSidebar.classList.toggle("show");
    });
}

// Close the mobile sidebar after selecting a menu item.
document.querySelectorAll(".store-link").forEach(function (link) {
    link.addEventListener("click", function () {
        if (storeSidebar) {
            storeSidebar.classList.remove("show");
        }
    });
});

// Dashboard: show only the first five rows until the owner asks for more.
document.querySelectorAll(".see-more-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
        var table = document.getElementById(btn.getAttribute("data-target"));
        if (!table) return;
        var rows = table.querySelectorAll(".dashboard-extra");
        var expanded = btn.getAttribute("data-expanded") === "1";
        rows.forEach(function (row) {
            row.style.display = expanded ? "none" : "table-row";
        });
        btn.setAttribute("data-expanded", expanded ? "0" : "1");
        btn.textContent = expanded ? "See More" : "See Less";
    });
});

// Keep the selected dashboard menu item highlighted for every section.
var sectionLinks = document.querySelectorAll(".store-link[data-section]");
function setActiveSection(id) {
    sectionLinks.forEach(function (link) {
        link.classList.toggle("active", link.getAttribute("data-section") === id);
    });
}
sectionLinks.forEach(function (link) {
    link.addEventListener("click", function () {
        var id = link.getAttribute("data-section");
        if (id) setActiveSection(id);
    });
});
var sections = document.querySelectorAll(".section-block[id]");
if ("IntersectionObserver" in window && sections.length) {
    var observer = new IntersectionObserver(
        function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting && document.getElementById(entry.target.id)) {
                    setActiveSection(entry.target.id);
                }
            });
        },
        { rootMargin: "-30% 0px -55% 0px", threshold: 0 },
    );
    sections.forEach(function (section) {
        observer.observe(section);
    });
}
