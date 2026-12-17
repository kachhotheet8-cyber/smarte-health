package com.example.smarth_Ehealth;

import android.Manifest;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.res.ColorStateList;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.provider.Settings;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.widget.FrameLayout;
import android.widget.ProgressBar;
import android.widget.Toast;
import androidx.activity.OnBackPressedCallback;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.core.app.ActivityCompat;
import com.getcapacitor.BridgeActivity;
import com.getcapacitor.BridgeWebChromeClient;
import com.getcapacitor.BridgeWebViewClient;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URISyntaxException;
import java.net.URL;
import java.util.Arrays;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class MainActivity extends BridgeActivity {

    private static final String PREFS_PERMISSIONS = "smart_ehealth_permissions";
    private static final String KEY_NOTIF_PROMPTED = "notif_permission_prompted";
    private static final Set<String> UPI_SCHEMES = new HashSet<>(
        Arrays.asList("upi", "tez", "phonepe", "paytmmp", "bhim")
    );
    private static final Map<String, String> UPI_PACKAGES = new HashMap<>();

    static {
        UPI_PACKAGES.put("gpay", "com.google.android.apps.nbu.paisa.user");
        UPI_PACKAGES.put("phonepe", "com.phonepe.app");
        UPI_PACKAGES.put("paytm", "net.one97.paytm");
        UPI_PACKAGES.put("bhim", "in.org.npci.upiapp");
    }

    private long lastBackPressAt = 0L;
    private ProgressBar topProgressBar;
    private final ExecutorService ioExecutor = Executors.newSingleThreadExecutor();

    private final ActivityResultLauncher<String> notificationPermissionLauncher = registerForActivityResult(
        new ActivityResultContracts.RequestPermission(),
        isGranted -> notifyJsPermissionResult(Boolean.TRUE.equals(isGranted))
    );

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        MedicineReminderReceiver.createNotificationChannel(this);
        setupTopProgressBar();
        setupWebViewPerformanceAndNavigation();
        setupJsBridge();
        setupPhoneBackNavigation();
    }

    @Override
    public void onResume() {
        super.onResume();
        if (getBridge() != null) {
            notifyJsPermissionResult(MedicineReminderReceiver.hasNotificationPermission(this));
        }
    }

    @Override
    public void onDestroy() {
        super.onDestroy();
        ioExecutor.shutdownNow();
    }

    private void setupTopProgressBar() {
        ViewGroup contentRoot = findViewById(android.R.id.content);
        if (contentRoot == null) {
            return;
        }
        topProgressBar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        topProgressBar.setMax(100);
        topProgressBar.setProgress(0);
        topProgressBar.setVisibility(View.GONE);
        topProgressBar.setProgressTintList(ColorStateList.valueOf(Color.parseColor("#2563EB")));
        topProgressBar.setProgressBackgroundTintList(ColorStateList.valueOf(Color.TRANSPARENT));

        int heightPx = Math.max(4, Math.round(4f * getResources().getDisplayMetrics().density));
        FrameLayout.LayoutParams params = new FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            heightPx,
            Gravity.TOP
        );
        contentRoot.addView(topProgressBar, params);
    }

    private void updateProgressBar(int progress) {
        if (topProgressBar == null) {
            return;
        }
        if (progress >= 100) {
            topProgressBar.setProgress(100);
            topProgressBar.postDelayed(() -> {
                if (topProgressBar != null) {
                    topProgressBar.setVisibility(View.GONE);
                }
            }, 180L);
        } else {
            if (topProgressBar.getVisibility() != View.VISIBLE) {
                topProgressBar.setVisibility(View.VISIBLE);
            }
            topProgressBar.setProgress(Math.max(8, progress));
        }
    }

    private void setupWebViewPerformanceAndNavigation() {
        if (getBridge() == null || getBridge().getWebView() == null) {
            return;
        }

        WebView webView = getBridge().getWebView();
        WebSettings settings = webView.getSettings();
        settings.setCacheMode(WebSettings.LOAD_DEFAULT);
        settings.setDomStorageEnabled(true);
        settings.setDatabaseEnabled(true);
        settings.setLoadWithOverviewMode(true);
        settings.setUseWideViewPort(true);
        settings.setTextZoom(100);
        webView.setOverScrollMode(View.OVER_SCROLL_NEVER);

        getBridge().setWebViewClient(new BridgeWebViewClient(getBridge()) {
            @Override
            public void onPageStarted(WebView view, String url, Bitmap favicon) {
                super.onPageStarted(view, url, favicon);
                runOnUiThread(() -> updateProgressBar(15));
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                super.onPageFinished(view, url);
                runOnUiThread(() -> updateProgressBar(100));
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri url = request != null ? request.getUrl() : null;
                if (url != null && handleExternalOrUpiUri(url)) {
                    return true;
                }
                return super.shouldOverrideUrlLoading(view, request);
            }
        });

        webView.setWebChromeClient(new BridgeWebChromeClient(getBridge()) {
            @Override
            public void onProgressChanged(WebView view, int newProgress) {
                super.onProgressChanged(view, newProgress);
                runOnUiThread(() -> updateProgressBar(newProgress));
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

    private void setupJsBridge() {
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

    private void copyToClipboard(String label, String text) {
        ClipboardManager clipboard = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
        if (clipboard != null) {
            clipboard.setPrimaryClip(ClipData.newPlainText(label, text));
        }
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

        @JavascriptInterface
        public void openPaymentAppSafely(String appKey, String upiId, String amountStr) {
            runOnUiThread(() -> {
                String safeUpi = (upiId != null && !upiId.isEmpty()) ? upiId : "kachhotheet17@okhdfcbank";
                String safeAmt = (amountStr != null && !amountStr.isEmpty()) ? amountStr : "";
                copyToClipboard("Smart E-Health UPI ID", safeUpi);

                String key = appKey != null ? appKey.toLowerCase(Locale.ROOT) : "";
                String pkg = UPI_PACKAGES.get(key);
                if (pkg != null) {
                    Intent launchIntent = getPackageManager().getLaunchIntentForPackage(pkg);
                    if (launchIntent != null) {
                        launchIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                        Toast.makeText(
                            MainActivity.this,
                            "UPI ID " + safeUpi + " copied! Pay ₹" + safeAmt + " via Scan QR or UPI ID.",
                            Toast.LENGTH_LONG
                        ).show();
                        try {
                            startActivity(launchIntent);
                            return;
                        } catch (ActivityNotFoundException ignored) {}
                    }
                }

                Toast.makeText(
                    MainActivity.this,
                    "Selected payment app not found. UPI ID " + safeUpi + " copied — please scan the QR code.",
                    Toast.LENGTH_LONG
                ).show();
            });
        }

        @JavascriptInterface
        public void saveQrImage(String qrUrl) {
            if (qrUrl == null || qrUrl.trim().isEmpty()) {
                return;
            }
            ioExecutor.execute(() -> {
                try {
                    URL url = new URL(qrUrl);
                    HttpURLConnection conn = (HttpURLConnection) url.openConnection();
                    conn.setConnectTimeout(10000);
                    conn.setReadTimeout(10000);
                    conn.connect();
                    if (conn.getResponseCode() != HttpURLConnection.HTTP_OK) {
                        runOnUiThread(() -> Toast.makeText(MainActivity.this, "Could not download QR image.", Toast.LENGTH_SHORT).show());
                        return;
                    }
                    ByteArrayOutputStream buffer = new ByteArrayOutputStream();
                    try (InputStream is = conn.getInputStream()) {
                        byte[] chunk = new byte[4096];
                        int read;
                        while ((read = is.read(chunk)) != -1) {
                            buffer.write(chunk, 0, read);
                        }
                    }
                    byte[] imageBytes = buffer.toByteArray();
                    String fileName = "smart_ehealth_upi_qr_" + System.currentTimeMillis() + ".png";

                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                        ContentValues values = new ContentValues();
                        values.put(MediaStore.Images.Media.DISPLAY_NAME, fileName);
                        values.put(MediaStore.Images.Media.MIME_TYPE, "image/png");
                        values.put(MediaStore.Images.Media.RELATIVE_PATH, Environment.DIRECTORY_PICTURES + "/SmartEHealth");
                        values.put(MediaStore.Images.Media.IS_PENDING, 1);

                        Uri uri = getContentResolver().insert(MediaStore.Images.Media.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY), values);
                        if (uri != null) {
                            try (OutputStream os = getContentResolver().openOutputStream(uri)) {
                                if (os != null) {
                                    os.write(imageBytes);
                                }
                            }
                            values.clear();
                            values.put(MediaStore.Images.Media.IS_PENDING, 0);
                            getContentResolver().update(uri, values, null, null);
                        }
                    } else {
                        File dir = getExternalFilesDir(Environment.DIRECTORY_PICTURES);
                        if (dir != null && (dir.exists() || dir.mkdirs())) {
                            File outFile = new File(dir, fileName);
                            try (FileOutputStream fos = new FileOutputStream(outFile)) {
                                fos.write(imageBytes);
                            }
                        }
                    }
                    runOnUiThread(() -> Toast.makeText(
                        MainActivity.this,
                        "QR saved! Open GPay/PhonePe/Paytm and select 'Scan from Gallery'.",
                        Toast.LENGTH_LONG
                    ).show());
                } catch (Exception e) {
                    runOnUiThread(() -> Toast.makeText(MainActivity.this, "Failed to save QR image.", Toast.LENGTH_SHORT).show());
                }
            });
        }
    }
}
