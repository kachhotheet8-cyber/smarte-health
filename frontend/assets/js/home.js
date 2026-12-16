// home.js
// Purpose: Theme button, doctor carousel and header hover/click effects.

document.addEventListener("DOMContentLoaded", function () {
    // =========================
    // 1. LIGHT / DARK MODE
    // =========================
    var themeButton = document.getElementById("themeBtn");

    if (themeButton) {
        // Get saved theme.
        var savedTheme = localStorage.getItem("theme");

        if (savedTheme == "dark") {
            document.body.classList.add("dark");
        }

        // Change theme when button is clicked.
        themeButton.addEventListener("click", function () {
            document.body.classList.toggle("dark");

            if (document.body.classList.contains("dark")) {
                localStorage.setItem("theme", "dark");
            } else {
                localStorage.setItem("theme", "light");
            }
        });
    }

    // =========================
    // 2. MOBILE TOP NAVIGATION
    // =========================
    var patientMobileMenuButton = document.getElementById("patientMobileMenuBtn");
    var patientNavMenu = document.getElementById("patientNavMenu");

    // On small screens, open and close the normal top navigation menu.
    if (patientMobileMenuButton && patientNavMenu) {
        patientMobileMenuButton.addEventListener("click", function () {
            var isOpen = patientNavMenu.classList.toggle("menu-open");
            patientMobileMenuButton.setAttribute("aria-expanded", isOpen ? "true" : "false");
            patientMobileMenuButton.textContent = isOpen ? "✕ Close" : "☰ Menu";
        });

        patientNavMenu.querySelectorAll(".nav-link").forEach(function (link) {
            link.addEventListener("click", function () {
                patientNavMenu.classList.remove("menu-open");
                patientMobileMenuButton.setAttribute("aria-expanded", "false");
                patientMobileMenuButton.textContent = "☰ Menu";
            });
        });
    }

    // =========================
    // 3. DOCTOR CAROUSEL
    // =========================
    var doctorBox = document.getElementById("doctorCarousel");
    var previousButton = document.querySelector(".carousel-prev");
    var nextButton = document.querySelector(".carousel-next");

    if (doctorBox) {
        if (previousButton) {
            previousButton.addEventListener("click", function () {
                doctorBox.scrollBy({
                    left: -300,
                    behavior: "smooth",
                });
            });
        }

        if (nextButton) {
            nextButton.addEventListener("click", function () {
                doctorBox.scrollBy({
                    left: 300,
                    behavior: "smooth",
                });
            });
        }
    }

    // =========================
    // 4. PATIENT HEADER NAVIGATION
    // =========================
    var navLinks = document.querySelectorAll(".nav-link");

    function setActiveNav(link) {
        navLinks.forEach(function (item) {
            item.classList.remove("active");
        });
        if (link) link.classList.add("active");
    }

    // Highlight the Doctor item when the home page opens at #doctors.
    function syncHomeSectionNav() {
        if (window.location.pathname.endsWith("/home") && window.location.hash === "#doctors") {
            var doctorLink = document.querySelector('.nav-link[href="/home#doctors"]');
            setActiveNav(doctorLink);
        }
    }

    navLinks.forEach(function (link) {
        link.addEventListener("click", function () {
            setActiveNav(link);
        });
    });

    window.addEventListener("hashchange", syncHomeSectionNav);
    syncHomeSectionNav();
});
