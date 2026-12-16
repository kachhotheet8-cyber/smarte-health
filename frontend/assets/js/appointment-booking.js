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

    // Payment screenshot preview and client-side file type validation.
    var screenshotInput = document.getElementById("paymentScreenshot");
    var previewWrap = document.getElementById("paymentPreviewWrap");
    var previewImg = document.getElementById("paymentScreenshotPreview");

    if (screenshotInput && previewWrap && previewImg) {
        screenshotInput.addEventListener("change", function () {
            var file = screenshotInput.files && screenshotInput.files[0];
            if (!file) {
                previewWrap.hidden = true;
                previewImg.removeAttribute("src");
                screenshotInput.setCustomValidity("");
                return;
            }
            var allowedTypes = ["image/png", "image/jpeg", "image/webp"];
            if (file.type && allowedTypes.indexOf(file.type.toLowerCase()) === -1) {
                screenshotInput.setCustomValidity("Please select a PNG, JPG, JPEG, or WEBP image.");
                previewWrap.hidden = true;
                previewImg.removeAttribute("src");
                return;
            }
            screenshotInput.setCustomValidity("");
            var reader = new FileReader();
            reader.onload = function (ev) {
                previewImg.src = ev.target && ev.target.result ? ev.target.result : "";
                previewWrap.hidden = !previewImg.src;
            };
            reader.readAsDataURL(file);
        });
    }

    // Clear custom validity on UTR / UPI Transaction ID edits.
    ["utrId", "upiTransactionId"].forEach(function (fieldId) {
        var el = document.getElementById(fieldId);
        if (!el) return;
        el.addEventListener("input", function () {
            el.setCustomValidity("");
        });
    });
});
