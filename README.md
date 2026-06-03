#  Amazon Seller Lead Scraper generics 

![Python](https://img.shields.io/badge/Python-3.8+-3776AB?style=flat-square&logo=python&logoColor=white)
![Selenium](https://img.shields.io/badge/Selenium-Automation-43B02A?style=flat-square&logo=selenium&logoColor=white)
![Excel](https://img.shields.io/badge/Export-Excel-217346?style=flat-square&logo=microsoftexcel&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)

> A free, automated desktop tool to find low-competition Amazon sellers — filtered by review count and country — and export qualified US-based leads to Excel.

---

## 📸 What It Does

Most Amazon research tools cost money. This one doesn't.

You enter a keyword, set a review limit (e.g. "under 300 reviews"), and the scraper:
- Scans Amazon search results and reads review counts **directly on the search page** (no wasted clicks)
- Visits only qualifying products
- Navigates to each seller's storefront and extracts their **legal business information**
- Filters out China, Hong Kong, Vietnam, and Japan sellers
- Exports clean US leads to Excel — ready to use

---

## ✨ Features

| Feature | Detail |
|---|---|
| 🎯 Smart filtering | Only visits products under your review threshold |
| 🏢 Business info extraction | Seller Name, Business Name, Full Address, Country |
| 🚫 Country exclusion | Auto-excludes CN / HK / VN / JP sellers |
| 📊 Excel export | Tab 1: US Leads / Tab 2: Other Countries |
| 🖥️ Live log window | See every step as it happens |
| 📋 Per-keyword summary | Stats after each keyword run |
| 💾 Settings screen | Save your default keywords |
| 🕓 History screen | View all past scraping runs |
| 📁 Auto-save | Excel saved to Desktop with timestamp |
| 📦 .exe build support | Package into a standalone Windows app |

---

## 🛠️ Tech Stack

- **Python 3.8+**
- **Selenium** — browser automation
- **webdriver-manager** — auto-manages ChromeDriver
- **openpyxl** — Excel export
- **Tkinter** — GUI (built into Python)
- **PyInstaller** — optional .exe packaging

---

## ⚡ Quick Start

**Requirements:** Python 3.8+ and Google Chrome (latest)

```bash
# 1. Clone the repo
git clone https://github.com/nabihahmed19-collab/amazon-seller-lead-scraper.git
cd amazon-seller-lead-scraper

# 2. Install dependencies
pip install selenium webdriver-manager openpyxl

# 3. Run
python scraper_gui.py
```

**Windows shortcut:** Double-click `RUN.bat`

---

## 📦 Build as .exe (Windows)

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "AmazonLeadScraper" scraper_gui.py
```

Or just double-click `BUILD_EXE.bat` — the `.exe` will be in `/dist` folder.

---

## 🔄 How It Works

```
Enter keyword + review limit + pages to scan
            ↓
Scan search results → read review counts inline
            ↓
Save only qualifying products to memory (by title)
            ↓
Visit ONLY those products — skip everything else
            ↓
Find "Sold by" link on each product page
            ↓
Open seller storefront → extract Detailed Seller Information
            ↓
Filter: exclude CN / HK / VN / JP
            ↓
Export US sellers to Excel (Tab 1) + others (Tab 2)
```

---

## 📊 Excel Output Format

| Column | Description |
|---|---|
| Product Link | Amazon product URL |
| Brand Name | Brand on the listing |
| Seller Name | Amazon storefront name |
| Business Name | Legal registered business name |
| Business Address | Full address from seller info page |
| Country | USA / China/HK / Vietnam / Other |

---

## 📈 Per-Keyword Summary

```
a) Products visited
b) China/HK/VN/JP excluded
c) No seller details found
d) Other country (non-CN, non-US)
e) US leads saved
```

---

## 🔧 Troubleshooting

| Problem | Fix |
|---|---|
| CAPTCHA appears | Solve it manually in the browser — scraper waits and continues |
| Chrome driver error | Update Google Chrome to latest version |
| 0 products found | Amazon layout may have changed — retry in 5 minutes |
| Excel permission error | Close the Excel file first, then retry |
| `pip` not recognized | Reinstall Python and check "Add to PATH" during setup |

---

## ⚠️ Disclaimer

For educational and research purposes only. Use responsibly and in accordance with [Amazon's Conditions of Use](https://www.amazon.com/gp/help/customer/display.html?nodeId=508088).

---

## 📄 License

MIT License — free to use, modify, and distribute.
