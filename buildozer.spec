# buildozer.spec
[app]
title = gemini strike
package.name = gs1
package.domain = org.example.gsmobile
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
version = 0.1.0
requirements = python3,kivy
orientation = landscape
fullscreen = 1
android.permissions = INTERNET,VIBRATE
android.api = 33
android.minapi = 21
android.ndk = 25b
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
