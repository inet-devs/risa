
set -e

echo "Building executable with PyInstaller..."
pyinstaller --onefile --name risa --icon=ico/icon.png --add-data "ico:ico" main.py

chmod +x ./dist/risa

echo "Build complete! Your executable is ready at ./dist/risa"