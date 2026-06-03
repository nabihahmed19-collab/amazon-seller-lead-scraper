@echo off
echo ========================================
echo   Amazon Seller Lead Scraper - Build EXE
echo ========================================
echo.
echo Installing PyInstaller...
pip install pyinstaller -q
echo.
echo Building .exe (this takes 2-3 minutes)...
pyinstaller --onefile --windowed --name "AmazonLeadScraper" scraper_gui.py
echo.
echo ========================================
echo DONE! Your .exe is in the /dist folder
echo ========================================
pause
