package com.example.smarth_Ehealth;

import android.Manifest;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.widget.Toast;
import androidx.activity.OnBackPressedCallback;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.core.app.ActivityCompat;
import com.getcapacitor.BridgeActivity;
import com.getcapacitor.BridgeWebViewClient;
import java.net.URISyntaxException;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Locale;
import java.util.Set;

public class MainActivity extends BridgeActivity {

    private static final String PREFS_PERMISSIONS = "smart_ehealth_permissions";
    private static final String KEY_NOTIF_PROMPTED = "notif_permission_prompted";
    private static final Set<String> UPI_SCHEMES = new HashSet<>(
        Arrays.asList("upi", "tez", "phonepe", "paytmmp", "bhim")
    );

    private long lastBackPressAt = 0L;

    private final ActivityResultLauncher<String> notificationPermissionLauncher = registerForActivityResult(
        new ActivityResultContracts.RequestPermission(),
        isGranted -> notifyJsPermissionResult(Boolean.TRUE.equals(isGranted))
    );

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        MedicineReminderReceiver.createNotificationChannel(this);
        setupWebViewNavigationAndUpiClient();
        setupJsNotificationBridge();
        setupPhoneBackNavigation();
    }

    @Override
    public void onResume() {
        super.onResume();
        if (getBridge() != null) {
            notifyJsPermissionResult(MedicineReminderReceiver.hasNotificationPermission(this));
        }
    }

    private void setupWebViewNavigationAndUpiClient() {
        if (getBridge() == null) {
            return;
        }

        getBridge().setWebViewClient(new BridgeWebViewClient(getBridge()) {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri url = request != null ? request.getUrl() : null;
                if (url != null && handleExternalOrUpiUri(url)) {
                    return true;
                }
                return super.shouldOverrideUrlLoading(view, request);
            }
        });
    }

    private boolean handleExternalOrUpiUri(Uri url) {
        String scheme = url.getScheme() != null ? url.getScheme().toLowerCase(Locale.ROOT) : "";
        if (UPI_SCHEMES.contains(scheme)) {
            Intent upiIntent = new Intent(Intent.ACTION_VIEW, url);
            try {
                startActivity(upiIntent);
            } catch (ActivityNotFoundException ex) {
                // Fall back to generic upi:// chooser if the chosen app is not installed
                String encodedQuery = url.getEncodedQuery();
                if (!"upi".equals(scheme) && encodedQuery != null && !encodedQuery.isEmpty()) {
                    try {
                        Uri genericUri = Uri.parse("upi://pay?" + encodedQuery);
                        Intent chooser = Intent.createChooser(new Intent(Intent.ACTION_VIEW, genericUri), "Select UPI Payment App");
                        startActivity(chooser);
                        return true;
                    } catch (ActivityNotFoundException ignored) {}
                }
                Toast.makeText(
                    MainActivity.this,
                    "No UPI payment app found on this phone. Please scan the QR code.",
                    Toast.LENGTH_LONG
                ).show();
            }
            return true;
        }

        if ("intent".equals(scheme)) {
            try {
                Intent parsed = Intent.parseUri(url.toString(), Intent.URI_INTENT_SCHEME);
                if (parsed != null) {
                    try {
                        startActivity(parsed);
                    } catch (ActivityNotFoundException ex) {
                        String fallbackUrl = parsed.getStringExtra("browser_fallback_url");
                        if (fallbackUrl != null && !fallbackUrl.isEmpty()) {
                            startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(fallbackUrl)));
                        }
                    }
                    return true;
                }
            } catch (URISyntaxException | ActivityNotFoundException ignored) {}
        }

        return false;
    }

    private void setupJsNotificationBridge() {
        if (getBridge() == null || getBridge().getWebView() == null) {
            return;
        }
        getBridge().getWebView().addJavascriptInterface(new AndroidAppBridge(), "SmartEHealthAndroid");
    }

    private void setupPhoneBackNavigation() {
        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {
            @Override
            public void handleOnBackPressed() {
                WebView webView = getBridge() != null ? getBridge().getWebView() : null;
                if (webView == null) {
                    finish();
                    return;
                }

                // Close an open modal <dialog> first before navigating back in WebView history
                webView.evaluateJavascript(
                    "(function(){var d=document.querySelector('dialog[open]');if(d){d.close();return 'closed';}return 'none';})()",
                    result -> {
                        if ("\"closed\"".equals(result)) {
                            return;
                        }
                        if (webView.canGoBack()) {
                            webView.goBack();
                            return;
                        }
                        long now = System.currentTimeMillis();
                        if (now - lastBackPressAt < 2000L) {
                            finish();
                        } else {
                            lastBackPressAt = now;
                            Toast.makeText(MainActivity.this, "Press back again to exit", Toast.LENGTH_SHORT).show();
                        }
                    }
                );
            }
        });
    }

    private void notifyJsPermissionResult(boolean granted) {
        if (getBridge() == null) {
            return;
        }
        getBridge().eval(
            "if(typeof window.__onAndroidNotifPermissionResult==='function'){window.__onAndroidNotifPermissionResult(" +
                granted +
                ");}",
            null
        );
    }

    private void openNotificationSettings() {
        Intent intent = new Intent();
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            intent.setAction(Settings.ACTION_APP_NOTIFICATION_SETTINGS);
            intent.putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName());
        } else {
            intent.setAction(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
            intent.setData(Uri.fromParts("package", getPackageName(), null));
        }
        try {
            startActivity(intent);
        } catch (ActivityNotFoundException ignored) {}
    }

    public class AndroidAppBridge {

        @JavascriptInterface
        public boolean hasNotificationPermission() {
            return MedicineReminderReceiver.hasNotificationPermission(MainActivity.this);
        }

        @JavascriptInterface
        public boolean shouldAskNotificationPermission() {
            if (hasNotificationPermission()) {
                return false;
            }
            if (Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU) {
                return false;
            }
            SharedPreferences prefs = getSharedPreferences(PREFS_PERMISSIONS, MODE_PRIVATE);
            boolean promptedBefore = prefs.getBoolean(KEY_NOTIF_PROMPTED, false);
            return !promptedBefore || ActivityCompat.shouldShowRequestPermissionRationale(MainActivity.this, Manifest.permission.POST_NOTIFICATIONS);
        }

        @JavascriptInterface
        public void requestNotificationPermission() {
            runOnUiThread(() -> {
                if (hasNotificationPermission()) {
                    notifyJsPermissionResult(true);
                    return;
                }
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                    getSharedPreferences(PREFS_PERMISSIONS, MODE_PRIVATE).edit().putBoolean(KEY_NOTIF_PROMPTED, true).apply();
                    notificationPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS);
                } else {
                    notifyJsPermissionResult(true);
                }
            });
        }

        @JavascriptInterface
        public void requestNotificationPermissionOrOpenSettings() {
            runOnUiThread(() -> {
                if (hasNotificationPermission()) {
                    notifyJsPermissionResult(true);
                    return;
                }
                if (shouldAskNotificationPermission()) {
                    requestNotificationPermission();
                } else {
                    openNotificationSettings();
                }
            });
        }

        @JavascriptInterface
        public void showMedicineNotification(String title, String body, int notificationId) {
            MedicineReminderReceiver.showNotification(MainActivity.this, title, body, notificationId);
        }

        @JavascriptInterface
        public void syncReminders(String remindersJson) {
            MedicineReminderReceiver.syncRemindersFromJson(MainActivity.this, remindersJson);
        }
    }
}
