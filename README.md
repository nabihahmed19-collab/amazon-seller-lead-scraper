# Amazon Seller Lead Scraper

A desktop tool that scrapes Amazon search results to find low-competition sellers with US-based business addresses. Built with Python + Selenium.

---

## Features

- Filter products by review count (custom threshold e.g. <300)
- Reads review counts **directly on search page** — no unnecessary clicks
- Only visits products that qualify — skips everything else
- Extracts from seller storefront: Seller Name, Business Name, Address, Country
- **Strictly excludes** China, Hong Kong, Vietnam, Japan sellers
- Exports to Excel — Tab 1: US Leads / Tab 2: Other Country
- Live log window showing every step in real time
- Per-keyword summary report after each keyword
- Settings screen to save default keywords
- History screen showing all past runs
- Auto-saves Excel to Desktop with timestamp

---

## Requirements

- Python 3.8+
- Google Chrome (latest version)

---

## Setup & Run

```bash
# Install dependencies
pip install selenium webdriver-manager openpyxl

# Run the app
python scraper_gui.py
```

**Windows shortcut:** Double-click `RUN.bat`

---

## Build .exe for Windows

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "AmazonLeadScraper" scraper_gui.py
```

**Windows shortcut:** Double-click `BUILD_EXE.bat`

The `.exe` will appear in `/dist` folder. Share it with anyone — they need no Python installed.

---

## How It Works

```
1. Enter keywords, review limit, pages
        ↓
2. Scan search page — read all review counts inline
        ↓
3. Save only <300 review products to memory (by title)
        ↓
4. Visit ONLY those products — skip everything else
        ↓
5. Find "Sold by" seller link on product page
        ↓
6. Open seller storefront → extract Detailed Seller Information
        ↓
7. Filter: exclude CN/HK/VN/JP → save US sellers to Excel
```

---

## Excel Output (saved to Desktop)

| Column | Description |
|---|---|
| Product Link | Amazon product URL |
| Brand Name | Brand on listing |
| Seller Name | Amazon storefront name |
| Business Name | Legal registered business name |
| Business Address | Full address from seller info |
| Country | USA / China/HK / Vietnam / Other |

---

## Per-Keyword Summary

After each keyword the tool prints:
```
a) Products visited
b) China/HK/VN/JP excluded
c) No seller details found
d) Other country (non-CN, non-US)
e) US leads saved
```

---

## Troubleshooting

| Problem | Fix |
|---|---|
| CAPTCHA in Chrome | Solve manually in browser window — scraper continues |
| Chrome driver error | Update Chrome to latest version |
| 0 products found | Amazon layout may have changed — retry in 5 min |
| Excel permission error | Close the Excel file first, then retry |
| pip not recognized | Reinstall Python and check "Add to PATH" during install |

---

## Disclaimer

For educational purposes only. Use responsibly and in accordance with Amazon's Terms of Service.
