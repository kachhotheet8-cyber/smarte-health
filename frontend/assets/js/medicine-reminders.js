// medicine-reminders.js
// Handles theme sync, day selection, form validation, delete confirmation, and live reminder checks.

document.addEventListener("DOMContentLoaded", function () {
    // 1. Theme support (supports both 'theme' and 'siteTheme' keys used across pages)
    var themeBtn = document.getElementById("themeBtn");
    var isDark = localStorage.getItem("theme") === "dark" || localStorage.getItem("siteTheme") === "dark";
    if (isDark) {
        document.body.classList.add("dark");
    }
    if (themeBtn) {
        themeBtn.addEventListener("click", function () {
            document.body.classList.toggle("dark");
            var mode = document.body.classList.contains("dark") ? "dark" : "light";
            localStorage.setItem("theme", mode);
            localStorage.setItem("siteTheme", mode);
        });
    }

    // 2. Select / deselect every day
    var selectAllBtn = document.getElementById("selectAllDaysBtn");
    var dayCheckboxes = Array.from(document.querySelectorAll('input[name="reminder_days"]'));
    var daysErrorMsg = document.getElementById("daysErrorMsg");

    function updateSelectAllLabel() {
        if (!selectAllBtn) return;
        var allChecked = dayCheckboxes.length > 0 && dayCheckboxes.every(function (cb) { return cb.checked; });
        selectAllBtn.textContent = allChecked ? "Clear All Days" : "Select Every Day";
    }

    if (selectAllBtn) {
        selectAllBtn.addEventListener("click", function () {
            var allChecked = dayCheckboxes.every(function (cb) { return cb.checked; });
            dayCheckboxes.forEach(function (cb) {
                cb.checked = !allChecked;
            });
            if (daysErrorMsg && !allChecked) {
                daysErrorMsg.hidden = true;
            }
            updateSelectAllLabel();
        });
    }

    dayCheckboxes.forEach(function (cb) {
        cb.addEventListener("change", function () {
            if (daysErrorMsg && dayCheckboxes.some(function (box) { return box.checked; })) {
                daysErrorMsg.hidden = true;
            }
            updateSelectAllLabel();
        });
    });

    // 3. Validate at least one day is checked on submit and ask for notification permission when adding a reminder
    var reminderForm = document.getElementById("reminderForm");
    var pendingReminderSubmit = false;

    function hasAndroidBridge() {
        return typeof window.SmartEHealthAndroid !== "undefined" && window.SmartEHealthAndroid !== null;
    }

    function submitReminderFormCleanly() {
        if (!reminderForm) return;
        pendingReminderSubmit = false;
        HTMLFormElement.prototype.submit.call(reminderForm);
    }

    // 4. Delete confirmation
    document.querySelectorAll(".delete-reminder-form").forEach(function (form) {
        form.addEventListener("submit", function (e) {
            if (!window.confirm("Delete this medicine reminder?")) {
                e.preventDefault();
            }
        });
    });

    // 5. Notification permission (Android APK native bridge + Browser Web Notifications) and live reminder checking
    var enableNotifyBtn = document.getElementById("enableNotifyBtn");
    var liveAlarmBanner = document.getElementById("liveAlarmBanner");
    var liveAlarmText = document.getElementById("liveAlarmText");
    var dismissAlarmBtn = document.getElementById("dismissAlarmBtn");
    var reminderMain = document.getElementById("reminderMain");

    function updateNotifyButtonState() {
        if (!enableNotifyBtn) return;
        if (hasAndroidBridge()) {
            if (window.SmartEHealthAndroid.hasNotificationPermission()) {
                enableNotifyBtn.textContent = "🔔 Notifications Enabled";
            } else if (!window.SmartEHealthAndroid.shouldAskNotificationPermission()) {
                enableNotifyBtn.textContent = "🔕 Enable Notifications in Settings";
            } else {
                enableNotifyBtn.textContent = "🔔 Enable Notification Alerts";
            }
            return;
        }
        if (!("Notification" in window)) return;
        if (Notification.permission === "granted") {
            enableNotifyBtn.textContent = "🔔 Browser Alerts Enabled";
        } else if (Notification.permission === "denied") {
            enableNotifyBtn.textContent = "🔕 Alerts Blocked in Browser";
        } else {
            enableNotifyBtn.textContent = "🔔 Enable Notification Alerts";
        }
    }

    window.__onAndroidNotifPermissionResult = function () {
        updateNotifyButtonState();
        if (pendingReminderSubmit) {
            submitReminderFormCleanly();
        }
    };

    if (reminderForm) {
        reminderForm.addEventListener("submit", function (e) {
            var anyDayChecked = dayCheckboxes.some(function (cb) { return cb.checked; });
            if (!anyDayChecked) {
                e.preventDefault();
                if (daysErrorMsg) {
                    daysErrorMsg.hidden = false;
                }
                if (dayCheckboxes[0]) {
                    dayCheckboxes[0].focus();
                }
                return;
            }

            if (hasAndroidBridge()) {
                if (
                    !window.SmartEHealthAndroid.hasNotificationPermission() &&
                    window.SmartEHealthAndroid.shouldAskNotificationPermission()
                ) {
                    e.preventDefault();
                    pendingReminderSubmit = true;
                    window.SmartEHealthAndroid.requestNotificationPermission();
                }
            } else if ("Notification" in window && Notification.permission === "default") {
                e.preventDefault();
                Notification.requestPermission()
                    .then(function () { updateNotifyButtonState(); })
                    .catch(function () {})
                    .then(function () { submitReminderFormCleanly(); });
            }
        });
    }

    if (enableNotifyBtn) {
        updateNotifyButtonState();
        enableNotifyBtn.addEventListener("click", function () {
            if (hasAndroidBridge()) {
                window.SmartEHealthAndroid.requestNotificationPermissionOrOpenSettings();
                return;
            }
            if (!("Notification" in window)) {
                window.alert("Your browser does not support desktop notifications. In-page alerts will still appear here.");
                return;
            }
            Notification.requestPermission().then(function () {
                updateNotifyButtonState();
            });
        });
    }

    // Fallback prompt after adding a reminder if permission is still pending in Android APK
    if (
        reminderMain &&
        reminderMain.getAttribute("data-ask-notification") === "1" &&
        hasAndroidBridge() &&
        !window.SmartEHealthAndroid.hasNotificationPermission() &&
        window.SmartEHealthAndroid.shouldAskNotificationPermission()
    ) {
        window.SmartEHealthAndroid.requestNotificationPermission();
    }

    if (dismissAlarmBtn && liveAlarmBanner) {
        dismissAlarmBtn.addEventListener("click", function () {
            liveAlarmBanner.hidden = true;
        });
    }

    var notifiedThisMinute = {};
    var dayNames = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

    function checkDueReminders() {
        fetch("/api/patient/medicine-reminders")
            .then(function (res) { return res.ok ? res.json() : null; })
            .then(function (data) {
                if (!data || !data.success || !Array.isArray(data.reminders)) return;

                if (hasAndroidBridge() && typeof window.SmartEHealthAndroid.syncReminders === "function") {
                    try {
                        window.SmartEHealthAndroid.syncReminders(JSON.stringify(data.reminders));
                    } catch (err) {}
                }

                var now = new Date();
                var todayName = dayNames[now.getDay()];
                var hh = String(now.getHours()).padStart(2, "0");
                var mm = String(now.getMinutes()).padStart(2, "0");
                var currentHHMM = hh + ":" + mm;
                var dateStamp = now.toISOString().slice(0, 10) + "_" + currentHHMM;

                data.reminders.forEach(function (rem) {
                    var key = rem.reminder_id + "_" + dateStamp;
                    if (notifiedThisMinute[key]) return;
                    if (rem.time_24 === currentHHMM && rem.days_list.indexOf(todayName) !== -1) {
                        notifiedThisMinute[key] = true;
                        var msg = "Take " + rem.medicine_name + " (" + rem.quantity_ml + ") scheduled for " + rem.time_display;
                        if (liveAlarmBanner && liveAlarmText) {
                            liveAlarmText.textContent = msg;
                            liveAlarmBanner.hidden = false;
                        }
                        if (hasAndroidBridge() && window.SmartEHealthAndroid.hasNotificationPermission()) {
                            window.SmartEHealthAndroid.showMedicineNotification(
                                "Smart E-Health Medicine Reminder",
                                msg,
                                Number(rem.reminder_id) || 1
                            );
                        } else if ("Notification" in window && Notification.permission === "granted") {
                            new Notification("Smart E-Health Medicine Reminder", { body: msg });
                        }
                    }
                });
            })
            .catch(function () {});
    }

    checkDueReminders();
    window.setInterval(checkDueReminders, 30000);
});
