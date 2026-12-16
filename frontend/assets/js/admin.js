// admin.js
// Purpose: Theme button and mobile sidebar for the admin dashboard.

document.addEventListener("DOMContentLoaded", function () {
    // ============================================================
    // 1. LIGHT / DARK MODE
    // Uses the same localStorage key as the Home Page.
    // ============================================================
    var themeButton = document.getElementById("themeBtn");

    if (themeButton) {
        var savedTheme = localStorage.getItem("theme");

        if (savedTheme == "dark") {
            document.body.classList.add("dark");
        }

        themeButton.addEventListener("click", function () {
            document.body.classList.toggle("dark");

            if (document.body.classList.contains("dark")) {
                localStorage.setItem("theme", "dark");
            } else {
                localStorage.setItem("theme", "light");
            }
        });
    }

    // ============================================================
    // 2. MOBILE SIDEBAR
    // ============================================================
    var menuButton = document.getElementById("menuBtn");
    var sidebar = document.getElementById("sidebar");

    if (menuButton && sidebar) {
        menuButton.addEventListener("click", function () {
            sidebar.classList.toggle("open");
        });
    }

    // Close the mobile sidebar after selecting a menu item.
    var sideLinks = document.querySelectorAll(".side-link");

    sideLinks.forEach(function (link) {
        link.addEventListener("click", function () {
            sideLinks.forEach(function (item) {
                item.classList.remove("active");
            });

            link.classList.add("active");

            if (sidebar) {
                sidebar.classList.remove("open");
            }
        });
    });
});
