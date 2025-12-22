param(
    [string]$IconPath = "icons\app_icon.ico",
    [string]$Name = "psutil-gui"
)

$ErrorActionPreference = "Stop"

# Use uv to ensure project deps are available, then call PyInstaller with packaging options.
uv run pyinstaller --noconfirm --clean --windowed --name $Name --icon $IconPath --add-data "$IconPath;icons" gui.py
