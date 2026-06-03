@echo off
echo Starting Amazon Seller Lead Scraper...
pip install selenium webdriver-manager openpyxl -q
python scraper_gui.py
pause
