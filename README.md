# Jewel Collections: Flask server + Android app

The app shows the website served by `server/`. Photos and data live on the server.

## 1. Test on your laptop (same Wi-Fi as the phone)
Windows PowerShell:

    cd server
    pip install -r requirements.txt
    $env:ADMIN_PASSWORD="choose-a-strong-password"
    $env:WHATSAPP_NUMBER="91XXXXXXXXXX"
    python app.py

Open http://localhost:5000, then on the phone http://<laptop-IP>:5000 (find the IP with `ipconfig`;
allow Python through the firewall on private networks).

## 2. Put it online (PythonAnywhere free account)
1. Upload the zip in the Files tab, then in a Bash console: `unzip jewel-app.zip`
2. Web tab > Add a new web app > Manual configuration > pick a Python version.
3. Edit the WSGI configuration file and replace its contents with (change YOURNAME and values):

        import os, sys
        os.environ["ADMIN_PASSWORD"] = "choose-a-strong-password"
        os.environ["SECRET_KEY"] = "a-long-random-string"
        os.environ["WHATSAPP_NUMBER"] = "91XXXXXXXXXX"
        os.environ["SHOP_NAME"] = "My Jewel Collections"
        sys.path.insert(0, "/home/YOURNAME/jewel-app/server")
        from app import app as application

4. If Flask is missing for that Python version: `pip3.X install --user -r jewel-app/server/requirements.txt`
5. Reload. Turn on "Force HTTPS" in the Web tab. Renew the free app each month.

## 3. Build the APK (GitHub Actions)
1. Create a private GitHub repository and upload the CONTENTS of this folder.
   `.github` is a hidden folder: check that `.github/workflows/build-apk.yml` arrived.
2. Actions tab > Build APK > Run workflow > enter your server address.
3. Download the `jewel-app-apk` artifact, unzip, and install `app-debug.apk` on the phone
   (allow "Install unknown apps").

Alternative: open the `android/` folder in Android Studio. The default address there is for the emulator.

## Before publishing on Play Store (not included)
Signed release bundle (.aab), your own package name and icon, current target API level,
privacy policy, login rate limiting, photo compression and backups.
