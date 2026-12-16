// doctor-availability.js
// Purpose: Small menu and theme helpers for the availability page.
document.addEventListener("DOMContentLoaded", function () {
    var menuButton = document.getElementById("menuBtn");
    var sidebar = document.querySelector(".doctor-sidebar");
    if (menuButton && sidebar) {
        menuButton.addEventListener("click", function () {
            sidebar.classList.toggle("open");
        });
    }
});
