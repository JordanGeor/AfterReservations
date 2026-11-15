
[app]

title = After
package.name = after
package.domain = org.afterreservations

source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,ttf,otf,xml
icon.filename = %(source.dir)s/assets/after.png
source.exclude_dirs = .git,.github,.venv,venv,backend,legacy,secrets,tests,__pycache__,.buildozer,bin
source.exclude_patterns = *_before_*.py,*_backup.py

version = 0.1.0

requirements = python3,kivy==2.3.1,requests,certifi,urllib3,charset-normalizer,idna

orientation = portrait
fullscreen = 0

android.permissions = INTERNET
android.api = 35
android.minapi = 26
android.archs = arm64-v8a
android.accept_sdk_license = True

# Μόνο για δοκιμές HTTP στο τοπικό δίκτυο
android.extra_manifest_application_arguments = android_manifest_args.xml

[buildozer]

log_level = 2
warn_on_root = 1
