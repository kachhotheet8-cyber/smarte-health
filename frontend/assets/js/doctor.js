// doctor.js
// Purpose: Handle the doctor dashboard theme button and mobile menu.

document.addEventListener("DOMContentLoaded", function () {
    // ------------------------------------------------------------
    // LIGHT / DARK MODE
    // ------------------------------------------------------------
    var themeButton = document.getElementById("themeBtn");

    // Read the saved theme from the browser.
    var savedTheme = localStorage.getItem("smartEhealthTheme");

    if (savedTheme === "dark") {
        document.body.classList.add("dark");
    }

    if (themeButton) {
        themeButton.addEventListener("click", function () {
            document.body.classList.toggle("dark");

            if (document.body.classList.contains("dark")) {
                localStorage.setItem("smartEhealthTheme", "dark");
            } else {
                localStorage.setItem("smartEhealthTheme", "light");
            }
        });
    }

    // ------------------------------------------------------------
    // MOBILE SIDEBAR
    // ------------------------------------------------------------
    var menuButton = document.getElementById("menuBtn");
    var sidebar = document.getElementById("doctorSidebar");

    if (menuButton && sidebar) {
        menuButton.addEventListener("click", function () {
            sidebar.classList.toggle("open");
        });

        // Close the sidebar after selecting a menu item on mobile.
        var links = sidebar.querySelectorAll(".doctor-link");

        links.forEach(function (link) {
            link.addEventListener("click", function () {
                sidebar.classList.remove("open");
            });
        });
    }
});
