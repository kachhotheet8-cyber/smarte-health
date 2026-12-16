// payment-apps.js
// Handles the Payment Application selector modal, UPI ID copy, and UPI app deep-link redirects (PhonePe, GPay, Paytm).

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
    var copyUpiBtn = document.getElementById("copyUpiIdBtn");

    // Copy UPI ID helper (works even on pages without the modal button)
    if (copyUpiBtn) {
        copyUpiBtn.addEventListener("click", function () {
            var upi = copyUpiBtn.getAttribute("data-upi-id") || "kachhotheet17@okhdfcbank";
            var originalLabel = copyUpiBtn.textContent;
            var markCopied = function () {
                copyUpiBtn.textContent = "✓ Copied";
                window.setTimeout(function () {
                    copyUpiBtn.textContent = originalLabel;
                }, 1800);
            };
            if (navigator.clipboard && navigator.clipboard.writeText) {
                navigator.clipboard.writeText(upi).then(markCopied).catch(function () {});
            } else {
                var temp = document.createElement("textarea");
                temp.value = upi;
                temp.setAttribute("readonly", "");
                temp.style.position = "absolute";
                temp.style.left = "-9999px";
                document.body.appendChild(temp);
                temp.select();
                try {
                    document.execCommand("copy");
                    markCopied();
                } catch (err) {}
                document.body.removeChild(temp);
            }
        });
    }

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
        // Use encodeURIComponent (%20 for spaces) instead of URLSearchParams (+) for GPay/UPI compatibility.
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
            var schemePrefix = btn.getAttribute("data-scheme") || "upi://pay";
            var info = buildUpiQuery();
            var deepLink = schemePrefix + "?" + info.query;
            var genericLink = "upi://pay?" + info.query;

            if (selectedInput) {
                selectedInput.value = appName;
            }
            if (statusBox) {
                statusBox.textContent = "Selected Payment App: " + appName + " • Fixed Amount: ₹" + info.amountStr;
                statusBox.hidden = false;
            }
            if (feedbackBox && feedbackText) {
                feedbackText.textContent =
                    "Redirecting to " + appName + " with fixed paying amount ₹" + info.amountStr +
                    " (UPI: " + FIXED_UPI_ID + "). Complete the payment, then upload the payment screenshot, UTR ID, and UPI Transaction ID below.";
                feedbackBox.hidden = false;
            }
            if (genericUpiLink) {
                genericUpiLink.href = genericLink;
            }

            // Redirect to the selected payment app with the locked paying amount
            window.location.href = deepLink;
        });
    });
});
