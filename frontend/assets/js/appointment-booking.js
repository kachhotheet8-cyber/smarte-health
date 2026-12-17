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

    // Payment screenshot preview and strict client-side verification.
    var screenshotInput = document.getElementById("paymentScreenshot");
    var previewWrap = document.getElementById("paymentPreviewWrap");
    var previewImg = document.getElementById("paymentScreenshotPreview");
    var utrInput = document.getElementById("utrId");
    var txnInput = document.getElementById("upiTransactionId");
    var appointmentForm = document.getElementById("appointmentForm");

    function hasTrivialPattern(val) {
        var low = (val || "").trim().toLowerCase();
        var unique = {};
        for (var i = 0; i < low.length; i++) unique[low.charAt(i)] = true;
        if (Object.keys(unique).length < 4) return true;
        var dummyWords = ["test", "fake", "dummy", "sample", "wrong", "asdf", "qwerty", "abcd", "none", "null"];
        for (var w = 0; w < dummyWords.length; w++) {
            if (low.indexOf(dummyWords[w]) !== -1) return true;
        }
        var seqRuns = ["0123456789", "1234567890", "2345678901", "9876543210", "8765432109", "7654321098"];
        for (var s = 0; s < seqRuns.length; s++) {
            if (low.indexOf(seqRuns[s]) !== -1) return true;
        }
        return false;
    }

    function validateUtrField() {
        if (!utrInput) return true;
        var val = (utrInput.value || "").trim().toUpperCase();
        if (!/^(\d{12}|[A-Z]{4}[A-Z0-9]{12,18})$/.test(val) || hasTrivialPattern(val)) {
            utrInput.setCustomValidity("Enter a valid 12-digit UTR / RRN (e.g. 435118294012) or real bank UTR.");
            return false;
        }
        utrInput.setCustomValidity("");
        return true;
    }

    function validateTxnField() {
        if (!txnInput) return true;
        var val = (txnInput.value || "").trim();
        if (!/^[A-Za-z0-9_-]{12,35}$/.test(val) || hasTrivialPattern(val)) {
            txnInput.setCustomValidity("Enter a valid 12-35 character UPI Transaction ID from your receipt.");
            return false;
        }
        txnInput.setCustomValidity("");
        return true;
    }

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
            if (file.size < 5 * 1024) {
                screenshotInput.setCustomValidity("Uploaded image is too small to be a valid payment screenshot.");
                previewWrap.hidden = true;
                previewImg.removeAttribute("src");
                return;
            }
            screenshotInput.setCustomValidity("");
            var reader = new FileReader();
            reader.onload = function (ev) {
                var dataUrl = ev.target && ev.target.result ? ev.target.result : "";
                if (!dataUrl) return;
                previewImg.onload = function () {
                    if (previewImg.naturalWidth < 240 || previewImg.naturalHeight < 300) {
                        screenshotInput.setCustomValidity("Image resolution is too small. Upload a full payment screenshot.");
                        previewWrap.hidden = true;
                    } else {
                        screenshotInput.setCustomValidity("");
                        previewWrap.hidden = false;
                    }
                };
                previewImg.src = dataUrl;
            };
            reader.readAsDataURL(file);
        });
    }

    if (utrInput) {
        utrInput.addEventListener("input", function () { utrInput.setCustomValidity(""); });
        utrInput.addEventListener("blur", validateUtrField);
    }
    if (txnInput) {
        txnInput.addEventListener("input", function () { txnInput.setCustomValidity(""); });
        txnInput.addEventListener("blur", validateTxnField);
    }
    if (appointmentForm) {
        appointmentForm.addEventListener("submit", function (e) {
            var okUtr = validateUtrField();
            var okTxn = validateTxnField();
            if (!okUtr || !okTxn || !appointmentForm.checkValidity()) {
                e.preventDefault();
                appointmentForm.reportValidity();
            }
        });
    }
});
