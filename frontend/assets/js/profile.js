// profile.js
// Purpose: Control the light/dark mode button on profile pages.

// Wait until the page is completely loaded.
document.addEventListener("DOMContentLoaded", function () {
    // Find the same theme button used on the home page.
    var themeButton = document.getElementById("themeBtn");

    if (themeButton) {
        // Read the theme saved by the home page or profile page.
        var savedTheme = localStorage.getItem("theme");

        // Apply dark mode if the user selected it before.
        if (savedTheme == "dark") {
            document.body.classList.add("dark");
        }

        // Change between light mode and dark mode.
        themeButton.addEventListener("click", function () {
            document.body.classList.toggle("dark");

            // Save the selected theme so it remains after page refresh.
            if (document.body.classList.contains("dark")) {
                localStorage.setItem("theme", "dark");
            } else {
                localStorage.setItem("theme", "light");
            }
        });
    }
});

// Show or hide password text when the eye button is clicked.
document.querySelectorAll(".password-toggle").forEach(function (button) {
    button.addEventListener("click", function () {
        var input = document.getElementById(button.getAttribute("data-target"));

        if (input.type === "password") {
            input.type = "text";
            button.textContent = "🙈";
        } else {
            input.type = "password";
            button.textContent = "👁";
        }
    });
});
