package com.example.smarth_Ehealth;

import android.Manifest;
import android.app.AlarmManager;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.os.Build;
import androidx.core.app.NotificationCompat;
import androidx.core.app.NotificationManagerCompat;
import androidx.core.content.ContextCompat;
import java.util.Calendar;
import java.util.HashSet;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONObject;

public class MedicineReminderReceiver extends BroadcastReceiver {

    public static final String CHANNEL_ID = "medicine_reminders";
    private static final String PREFS_NAME = "smart_ehealth_reminders";
    private static final String KEY_IDS = "scheduled_ids";

    private static final String EXTRA_ID = "reminder_id";
    private static final String EXTRA_MEDICINE = "medicine_name";
    private static final String EXTRA_QTY = "quantity_ml";
    private static final String EXTRA_TIME_24 = "time_24";
    private static final String EXTRA_TIME_DISPLAY = "time_display";
    private static final String EXTRA_DAYS_CSV = "days_csv";

    @Override
    public void onReceive(Context context, Intent intent) {
        if (intent == null) {
            return;
        }
        int reminderId = intent.getIntExtra(EXTRA_ID, 1);
        String medicineName = intent.getStringExtra(EXTRA_MEDICINE);
        String quantityMl = intent.getStringExtra(EXTRA_QTY);
        String time24 = intent.getStringExtra(EXTRA_TIME_24);
        String timeDisplay = intent.getStringExtra(EXTRA_TIME_DISPLAY);
        String daysCsv = intent.getStringExtra(EXTRA_DAYS_CSV);

        if (medicineName == null || medicineName.isEmpty()) {
            medicineName = "Medicine";
        }
        String dosePart = (quantityMl != null && !quantityMl.isEmpty()) ? " (" + quantityMl + ")" : "";
        String timePart = (timeDisplay != null && !timeDisplay.isEmpty()) ? " scheduled for " + timeDisplay : "";
        String body = "Take " + medicineName + dosePart + timePart;

        showNotification(context, "Smart E-Health Medicine Reminder", body, reminderId);

        // Schedule the next occurrence for this recurring reminder
        if (time24 != null && daysCsv != null && !daysCsv.isEmpty()) {
            scheduleSingleReminder(context, reminderId, medicineName, quantityMl, time24, timeDisplay, daysCsv, true);
        }
    }

    public static void createNotificationChannel(Context context) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationManager manager = context.getSystemService(NotificationManager.class);
            if (manager == null) {
                return;
            }
            NotificationChannel existing = manager.getNotificationChannel(CHANNEL_ID);
            if (existing == null) {
                NotificationChannel channel = new NotificationChannel(
                    CHANNEL_ID,
                    "Medicine Reminders",
                    NotificationManager.IMPORTANCE_HIGH
                );
                channel.setDescription("Alerts for scheduled Smart E-Health medicine doses.");
                channel.enableVibration(true);
                manager.createNotificationChannel(channel);
            }
        }
    }

    public static boolean hasNotificationPermission(Context context) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            return ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED;
        }
        return true;
    }

    public static void showNotification(Context context, String title, String body, int notificationId) {
        createNotificationChannel(context);
        if (!hasNotificationPermission(context)) {
            return;
        }

        Intent launchIntent = new Intent(context, MainActivity.class);
        launchIntent.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent contentIntent = PendingIntent.getActivity(
            context,
            notificationId,
            launchIntent,
            PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );

        NotificationCompat.Builder builder = new NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(R.mipmap.ic_launcher)
            .setContentTitle(title != null && !title.isEmpty() ? title : "Smart E-Health Medicine Reminder")
            .setContentText(body != null ? body : "Time to take your medicine.")
            .setStyle(new NotificationCompat.BigTextStyle().bigText(body))
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setAutoCancel(true)
            .setContentIntent(contentIntent);

        try {
            NotificationManagerCompat.from(context).notify(notificationId, builder.build());
        } catch (SecurityException ignored) {}
    }

    public static void syncRemindersFromJson(Context context, String remindersJson) {
        if (remindersJson == null || remindersJson.trim().isEmpty()) {
            return;
        }
        AlarmManager alarmManager = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
        if (alarmManager == null) {
            return;
        }

        SharedPreferences prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
        Set<String> oldIds = prefs.getStringSet(KEY_IDS, new HashSet<>());
        if (oldIds != null) {
            for (String idStr : oldIds) {
                try {
                    int oldId = Integer.parseInt(idStr);
                    PendingIntent pi = buildPendingIntent(context, oldId, "", "", "", "", "", PendingIntent.FLAG_NO_CREATE | PendingIntent.FLAG_IMMUTABLE);
                    if (pi != null) {
                        alarmManager.cancel(pi);
                        pi.cancel();
                    }
                } catch (Exception ignored) {}
            }
        }

        Set<String> newIds = new HashSet<>();
        try {
            JSONArray array = new JSONArray(remindersJson);
            for (int i = 0; i < array.length(); i++) {
                JSONObject item = array.optJSONObject(i);
                if (item == null || !item.optBoolean("is_active", true)) {
                    continue;
                }
                int reminderId = item.optInt("reminder_id", i + 1);
                String medicineName = item.optString("medicine_name", "Medicine");
                String quantityMl = item.optString("quantity_ml", "");
                String time24 = item.optString("time_24", "");
                String timeDisplay = item.optString("time_display", time24);
                JSONArray daysArr = item.optJSONArray("days_list");
                StringBuilder daysCsv = new StringBuilder();
                if (daysArr != null) {
                    for (int j = 0; j < daysArr.length(); j++) {
                        if (j > 0) daysCsv.append(",");
                        daysCsv.append(daysArr.optString(j));
                    }
                }
                if (!time24.isEmpty() && daysCsv.length() > 0) {
                    scheduleSingleReminder(context, reminderId, medicineName, quantityMl, time24, timeDisplay, daysCsv.toString(), false);
                    newIds.add(String.valueOf(reminderId));
                }
            }
        } catch (Exception ignored) {}

        prefs.edit().putStringSet(KEY_IDS, newIds).apply();
    }

    private static void scheduleSingleReminder(
        Context context,
        int reminderId,
        String medicineName,
        String quantityMl,
        String time24,
        String timeDisplay,
        String daysCsv,
        boolean forceFutureDay
    ) {
        AlarmManager alarmManager = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
        if (alarmManager == null) {
            return;
        }
        long triggerAt = computeNextTriggerMillis(time24, daysCsv, forceFutureDay);
        if (triggerAt <= 0L) {
            return;
        }

        PendingIntent pi = buildPendingIntent(
            context,
            reminderId,
            medicineName,
            quantityMl,
            time24,
            timeDisplay,
            daysCsv,
            PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );
        if (pi == null) {
            return;
        }
        alarmManager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, triggerAt, pi);
    }

    private static PendingIntent buildPendingIntent(
        Context context,
        int reminderId,
        String medicineName,
        String quantityMl,
        String time24,
        String timeDisplay,
        String daysCsv,
        int flags
    ) {
        Intent intent = new Intent(context, MedicineReminderReceiver.class);
        intent.putExtra(EXTRA_ID, reminderId);
        intent.putExtra(EXTRA_MEDICINE, medicineName);
        intent.putExtra(EXTRA_QTY, quantityMl);
        intent.putExtra(EXTRA_TIME_24, time24);
        intent.putExtra(EXTRA_TIME_DISPLAY, timeDisplay);
        intent.putExtra(EXTRA_DAYS_CSV, daysCsv);
        return PendingIntent.getBroadcast(context, reminderId, intent, flags);
    }

    private static long computeNextTriggerMillis(String time24, String daysCsv, boolean forceFuture) {
        String[] parts = time24.split(":");
        if (parts.length < 2) {
            return -1L;
        }
        int hour;
        int minute;
        try {
            hour = Integer.parseInt(parts[0].trim());
            minute = Integer.parseInt(parts[1].trim());
        } catch (NumberFormatException e) {
            return -1L;
        }

        Set<Integer> allowedDays = new HashSet<>();
        for (String day : daysCsv.split(",")) {
            int calDay = mapDayName(day.trim());
            if (calDay != -1) {
                allowedDays.add(calDay);
            }
        }
        if (allowedDays.isEmpty()) {
            return -1L;
        }

        long now = System.currentTimeMillis();
        long minOffset = forceFuture ? 60_000L : 5_000L;
        Calendar candidate = Calendar.getInstance();
        candidate.set(Calendar.HOUR_OF_DAY, hour);
        candidate.set(Calendar.MINUTE, minute);
        candidate.set(Calendar.SECOND, 0);
        candidate.set(Calendar.MILLISECOND, 0);

        for (int offset = 0; offset <= 7; offset++) {
            Calendar check = (Calendar) candidate.clone();
            check.add(Calendar.DAY_OF_YEAR, offset);
            if (allowedDays.contains(check.get(Calendar.DAY_OF_WEEK)) && check.getTimeInMillis() > now + minOffset) {
                return check.getTimeInMillis();
            }
        }
        return -1L;
    }

    private static int mapDayName(String day) {
        switch (day) {
            case "Sun":
                return Calendar.SUNDAY;
            case "Mon":
                return Calendar.MONDAY;
            case "Tue":
                return Calendar.TUESDAY;
            case "Wed":
                return Calendar.WEDNESDAY;
            case "Thu":
                return Calendar.THURSDAY;
            case "Fri":
                return Calendar.FRIDAY;
            case "Sat":
                return Calendar.SATURDAY;
            default:
                return -1;
        }
    }
}
