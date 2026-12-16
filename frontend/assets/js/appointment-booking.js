// appointment-booking.js
// Simple JavaScript for the appointment page.

document.addEventListener("DOMContentLoaded", function () {
    // Use the same saved light/dark theme as the Home Page.
    var themeButton = document.getElementById("themeBtn");
    var savedTheme = localStorage.getItem("theme");

    if (savedTheme === "dark") {
        document.body.classList.add("dark");
    }

    if (themeButton) {
        themeButton.addEventListener("click", function () {
            document.body.classList.toggle("dark");

            if (document.body.classList.contains("dark")) {
                localStorage.setItem("theme", "dark");
            } else {
                localStorage.setItem("theme", "light");
            }
        });
    }

    // Highlight the selected appointment type card.
    var typeInputs = document.querySelectorAll('input[name="appointment_type"]');

    typeInputs.forEach(function (input) {
        input.addEventListener("change", function () {
            document.querySelectorAll(".appointment-type-card").forEach(function (card) {
                card.classList.remove("selected");
            });

            if (input.checked) {
                input.closest(".appointment-type-card").classList.add("selected");
            }
        });
    });
});
