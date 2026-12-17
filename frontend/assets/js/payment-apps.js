// payment-apps.js
// Handles the Payment Application selector modal, UPI ID copy, QR download/save, and safe UPI app launch.

document.addEventListener("DOMContentLoaded", function () {
    var openBtn = document.getElementById("openPaymentAppsBtn");
    var dialog = document.getElementById("paymentAppsDialog");
    var closeBtn = document.getElementById("closePaymentAppsBtn");
    var appButtons = document.querySelectorAll(".payment-app-option");
    var selectedInput = document.getElementById("selectedPaymentApp");
    var statusBox = document.getElementById("paymentAppStatus");
    var feedbackBox = document.getElementById("upiRedirectFeedback");
    var feedbackText = document.getElementById("upiRedirectFeedbackText");
    var genericUpiLink = document.getElementById("genericUpiLink");

    function hasAndroidBridge() {
        return typeof window.SmartEHealthAndroid !== "undefined" && window.SmartEHealthAndroid !== null;
    }

    function copyTextWithFeedback(text, btn, tempLabel) {
        var originalLabel = btn ? btn.textContent : "";
        var markDone = function () {
            if (!btn) return;
            btn.textContent = tempLabel || "✓ Copied";
            window.setTimeout(function () {
                btn.textContent = originalLabel;
            }, 1800);
        };
        if (navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(text).then(markDone).catch(function () {});
        } else {
            var temp = document.createElement("textarea");
            temp.value = text;
            temp.setAttribute("readonly", "");
            temp.style.position = "absolute";
            temp.style.left = "-9999px";
            document.body.appendChild(temp);
            temp.select();
            try {
                document.execCommand("copy");
                markDone();
            } catch (err) {}
            document.body.removeChild(temp);
        }
    }

    // Bind Copy UPI ID buttons (on booking card & inside modal)
    ["copyUpiIdBtn", "modalCopyUpiBtn"].forEach(function (id) {
        var btn = document.getElementById(id);
        if (!btn) return;
        btn.addEventListener("click", function () {
            var upi = btn.getAttribute("data-upi-id") || "kachhotheet17@okhdfcbank";
            copyTextWithFeedback(upi, btn, "✓ Copied");
        });
    });

    // Bind Save QR Photo buttons (saves to Gallery inside APK, downloads in browser)
    ["saveQrBtn", "modalSaveQrBtn"].forEach(function (id) {
        var btn = document.getElementById(id);
        if (!btn) return;
        btn.addEventListener("click", function () {
            var relSrc = btn.getAttribute("data-qr-src") || "uploads/payment-qr.png";
            var absUrl = new URL(relSrc, window.location.href).href;
            var orig = btn.textContent;
            if (hasAndroidBridge() && typeof window.SmartEHealthAndroid.saveQrImage === "function") {
                window.SmartEHealthAndroid.saveQrImage(absUrl);
                btn.textContent = "✓ Saving QR...";
                window.setTimeout(function () {
                    btn.textContent = orig;
                }, 2000);
                return;
            }
            var a = document.createElement("a");
            a.href = absUrl;
            a.download = "smart-ehealth-payment-qr.png";
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            btn.textContent = "✓ Saved";
            window.setTimeout(function () {
                btn.textContent = orig;
            }, 1800);
        });
    });

    if (!openBtn || !dialog) return;

    // Lock the server-rendered payment parameters once on page load so users cannot alter the amount.
    var parsedAmount = parseFloat(openBtn.getAttribute("data-amount") || "0");
    var FIXED_AMOUNT_STR = isNaN(parsedAmount) || parsedAmount < 0 ? "0.00" : parsedAmount.toFixed(2);
    var FIXED_UPI_ID = openBtn.getAttribute("data-upi-id") || "kachhotheet17@okhdfcbank";
    var FIXED_MERCHANT = openBtn.getAttribute("data-merchant") || "Kachhot Heet";
    var FIXED_NOTE = openBtn.getAttribute("data-note") || "Smart E-Health Payment";

    // Fallback for browsers without native closedby="any" support
    if (!("closedBy" in HTMLDialogElement.prototype)) {
        var pressedOutside = false;
        var isOutside = function (e) {
            var r = dialog.getBoundingClientRect();
            return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
        };
        dialog.addEventListener("pointerdown", function (e) {
            pressedOutside = isOutside(e);
        });
        dialog.addEventListener("pointerup", function (e) {
            if (pressedOutside && isOutside(e)) {
                dialog.close();
            }
        });
    }

    openBtn.addEventListener("click", function () {
        if (feedbackBox) feedbackBox.hidden = true;
        dialog.showModal();
    });

    if (closeBtn) {
        closeBtn.addEventListener("click", function () {
            dialog.close();
        });
    }

    function buildUpiQuery() {
        var pairs = [
            ["pa", FIXED_UPI_ID],
            ["pn", FIXED_MERCHANT],
            ["am", FIXED_AMOUNT_STR],
            ["cu", "INR"],
            ["tn", FIXED_NOTE]
        ];
        var query = pairs.map(function (kv) {
            return encodeURIComponent(kv[0]) + "=" + encodeURIComponent(kv[1]);
        }).join("&");
        return { query: query, amountStr: FIXED_AMOUNT_STR };
    }

    appButtons.forEach(function (btn) {
        btn.addEventListener("click", function () {
            var appName = btn.getAttribute("data-app") || "Online Payment";
            var appKey = btn.getAttribute("data-app-key") || "upi";
            var schemePrefix = btn.getAttribute("data-scheme") || "upi://pay";
            var info = buildUpiQuery();
            var genericLink = "upi://pay?" + info.query;

            if (selectedInput) {
                selectedInput.value = appName;
            }
            if (statusBox) {
                statusBox.textContent = "Selected Payment App: " + appName + " • Fixed Amount: ₹" + info.amountStr;
                statusBox.hidden = false;
            }
            if (genericUpiLink) {
                genericUpiLink.href = genericLink;
            }

            copyTextWithFeedback(FIXED_UPI_ID, null, "");

            // Inside Android APK: launch the payment app cleanly via package launcher
            // instead of firing an unsigned upi:// deep-link that triggers security warnings.
            if (hasAndroidBridge() && typeof window.SmartEHealthAndroid.openPaymentAppSafely === "function") {
                if (feedbackBox && feedbackText) {
                    feedbackText.textContent =
                        "UPI ID " + FIXED_UPI_ID + " copied! Opening " + appName +
                        " safely. Scan the saved QR or paste the UPI ID to pay ₹" + info.amountStr +
                        ", then upload your payment screenshot, UTR ID, and UPI Transaction ID below.";
                    feedbackBox.hidden = false;
                }
                window.SmartEHealthAndroid.openPaymentAppSafely(appKey, FIXED_UPI_ID, info.amountStr);
                return;
            }

            // Browser fallback
            if (feedbackBox && feedbackText) {
                feedbackText.textContent =
                    "UPI ID " + FIXED_UPI_ID + " copied! Opening " + appName + " with fixed amount ₹" +
                    info.amountStr + ". After paying, upload the screenshot, UTR ID, and UPI Transaction ID.";
                feedbackBox.hidden = false;
            }
            window.location.href = schemePrefix + "?" + info.query;
        });
    });
});
