[app]
title = Vidmaker
package.name = vidmaker
package.domain = org.vidmaker
source.dir = .
source.include_exts = py,png,txt,java,xml
source.exclude_dirs = .github,bin,.buildozer
version = 0.1
requirements = python3==3.11.9,hostpython3==3.11.9,kivy==2.3.1,pillow,pyjnius,android
orientation = portrait
fullscreen = 0
icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/presplash.png
android.archs = arm64-v8a
android.api = 36
android.minapi = 24
android.ndk = 28c
android.accept_sdk_license = True
android.permissions = READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE
android.add_src = java_src/src
android.extra_manifest_xml = java_src/queries.xml
p4a.branch = v2026.05.09

[buildozer]
log_level = 2
warn_on_root = 1
