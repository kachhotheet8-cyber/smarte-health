# Smart E-Health -> Android APK (step by step)

This is a Flask website, so the APK is a small Android app that opens your
HOSTED website. Do the steps in order.

## 1. Free database (TiDB Cloud)
1. tidbcloud.com -> Create Resource -> Starter (MySQL Compatible), spending limit 0.
2. Connect -> Generate password. Note host, port 4000, user, password.
3. Database name: use `test` (it already exists). Tables are created automatically
   when the app starts (init_db_schema), nothing to import.

## 2. Put code on GitHub
Run in the project root (this folder):
    git init
    git add .
    git status        <- make sure .env is NOT listed
    git commit -m "first commit"
Create an empty repo on github.com, then run the two commands it shows
(git remote add origin ... / git push -u origin main).

## 3. Deploy on Render (free)
New -> Web Service -> pick the repo
    Root Directory : backend
    Build Command  : pip install -r requirements.txt
    Start Command  : gunicorn app:app
    Instance type  : Free
Environment tab (add these):
    DB_HOST, DB_PORT=4000, DB_USER, DB_PASSWORD, DB_NAME=test,
    DB_SSL=true, SECRET_KEY=<long random text>
Open your https://<name>.onrender.com link in the phone browser: the site must work.

## 4. Build the APK
1. Edit capacitor.config.json in the project root: replace
   https://YOUR-SERVICE-NAME.onrender.com with your real Render link.
2. In a terminal in the project root:
       npm install
       npx cap sync android
3. Android Studio -> File > Open -> select the `android` folder.
   Wait for Gradle sync (if it asks to upgrade Gradle/AGP click "Remind me later").
4. Build > Generate App Bundles or APKs > Generate APKs -> click "locate".
   File: android/app/build/outputs/apk/debug/app-debug.apk
5. Copy the APK to the phone and install it.

Notes
- Render free sleeps after ~15 min: first open can take about a minute.
- Photos/PDFs uploaded through the site are stored on Render's temporary disk
  and are lost on redeploy/restart. Fine for a demo; for real use, use cloud storage.
- Change the Render link later? Edit capacitor.config.json, run `npx cap sync android`,
  rebuild the APK.
