// doctor-profile.js
// Purpose: Handle the light/dark mode on the doctor profile pages.

document.addEventListener("DOMContentLoaded", function () {
    var themeButton = document.getElementById("themeBtn");
    var savedTheme = localStorage.getItem("smartEhealthTheme");

    // Use the same saved theme as the other Smart E-Health pages.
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
});

// Show the selected doctor profile photo before saving.
const photoInput = document.getElementById("profile_photo");
const photoPreview = document.getElementById("doctorPhotoPreview");
if (photoInput && photoPreview) {
    photoInput.addEventListener("change", function () {
        const file = this.files[0];
        if (file) {
            photoPreview.src = URL.createObjectURL(file);
        }
    });
}
