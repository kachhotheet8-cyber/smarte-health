// payment-apps.js
// Handles the Payment Application selector modal and UPI app deep-link redirects (PhonePe, GPay, Paytm).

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

    if (!openBtn || !dialog) return;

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
        var amountRaw = parseFloat(openBtn.getAttribute("data-amount") || "0");
        var amountStr = isNaN(amountRaw) ? "0.00" : amountRaw.toFixed(2);
        var upiId = openBtn.getAttribute("data-upi-id") || "smartehealth@upi";
        var merchant = openBtn.getAttribute("data-merchant") || "Smart E-Health Platform";
        var note = openBtn.getAttribute("data-note") || "Smart E-Health Payment";

        var params = new URLSearchParams({
            pa: upiId,
            pn: merchant,
            am: amountStr,
            cu: "INR",
            tn: note
        });
        return { query: params.toString(), amountStr: amountStr };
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
                statusBox.textContent = "Selected Payment App: " + appName + " • Amount: ₹" + info.amountStr;
                statusBox.hidden = false;
            }
            if (feedbackBox && feedbackText) {
                feedbackText.textContent =
                    "Redirecting to " + appName + " with paying amount ₹" + info.amountStr +
                    ". Complete the payment in " + appName + ", then check confirmation and submit.";
                feedbackBox.hidden = false;
            }
            if (genericUpiLink) {
                genericUpiLink.href = genericLink;
            }

            // Redirect to the selected payment app with the paying amount
            window.location.href = deepLink;
        });
    });
});
