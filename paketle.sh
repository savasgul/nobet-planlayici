#!/bin/zsh
# Nöbet Planlayıcı'yı .app ve .dmg olarak paketler.
# Kullanım:  ./paketle.sh        (çıktı: dist/NobetPlanlayici.dmg)
# Not: Uygulama, paketlendiği Mac'in işlemci türünde çalışır (Apple Silicon -> arm64).
set -e
cd "$(dirname "$0")"

PY=.venv/bin/python
AD="Nobet Planlayici"
SURUM=$($PY -c "import nobet; print(nobet.SURUM)")

$PY -m pip install -q pyinstaller

rm -rf build "dist/$AD.app" "dist/NobetPlanlayici.dmg" dist/dmg_icerik

$PY -m PyInstaller --noconfirm --windowed \
  --name "$AD" \
  --osx-bundle-identifier "com.nobetplanlayici.app" \
  --collect-all ortools \
  --collect-submodules keyring \
  --exclude-module tkinter \
  uygulama.py

# Görünen ad, sürüm ve Masaüstü'ne yazma izni açıklaması
PLIST="dist/$AD.app/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Add :CFBundleDisplayName string Nöbet Planlayıcı" "$PLIST" 2>/dev/null || \
  /usr/libexec/PlistBuddy -c "Set :CFBundleDisplayName Nöbet Planlayıcı" "$PLIST"
/usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString $SURUM" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :NSDesktopFolderUsageDescription string Oluşturulan Excel çizelgeleri Masaüstüne kaydedilir." "$PLIST" 2>/dev/null || true
/usr/libexec/PlistBuddy -c "Add :LSApplicationCategoryType string public.app-category.productivity" "$PLIST" 2>/dev/null || true

# İmzasız dağıtım: yerel (ad-hoc) imza; ilk açılışta Gizlilik ve Güvenlik > Yine de Aç gerekir
# Masaüstü/iCloud klasörünün eklediği gizli öznitelikler imzayı bozar
xattr -cr "dist/$AD.app"
codesign --force --deep --sign - "dist/$AD.app"
rm -rf "dist/$AD"  # ara klasör

# DMG: uygulama + Uygulamalar klasörüne kısayol
mkdir -p dist/dmg_icerik
cp -R "dist/$AD.app" dist/dmg_icerik/
ln -s /Applications dist/dmg_icerik/Applications
hdiutil create -volname "Nöbet Planlayıcı" -srcfolder dist/dmg_icerik -ov -format UDZO dist/NobetPlanlayici.dmg
rm -rf dist/dmg_icerik

echo "Hazır: dist/$AD.app ve dist/NobetPlanlayici.dmg"
