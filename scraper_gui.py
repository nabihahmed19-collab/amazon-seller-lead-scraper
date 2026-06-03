"""
Amazon Seller Lead Scraper — Amazon Lead Scraper Desktop App
Built with tkinter (no extra GUI deps needed)
Scraper engine: Selenium + ChromeDriver (auto-managed)
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
import json
import os
import re
import time
import sys
import subprocess
from datetime import datetime
from pathlib import Path

# ── Auto-install dependencies ──────────────────────────────────────────
def install_deps():
    pkgs = ['selenium', 'webdriver-manager', 'openpyxl']
    for pkg in pkgs:
        try:
            __import__(pkg.replace('-','_').split('[')[0])
        except ImportError:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', pkg, '-q'])

install_deps()

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import openpyxl

# ── Paths ──────────────────────────────────────────────────────────────
APP_DIR     = Path(os.path.dirname(os.path.abspath(__file__)))
SETTINGS    = APP_DIR / 'settings.json'
HISTORY     = APP_DIR / 'history.json'
DESKTOP     = Path(os.path.expanduser('~/Desktop'))

# ── Default settings ───────────────────────────────────────────────────
DEFAULT_SETTINGS = {
    'max_reviews': 300,
    'max_pages': 4,
    'keywords': ['dog harness', 'cat litter box', 'dog water bottle']
}

EXCLUDE_COUNTRIES = [
    'china','chinese','hong kong','hongkong','vietnam','viet nam',
    'japan','japanese','shenzhen','guangzhou','beijing','shanghai',
    'hangzhou','fujian','zhejiang','guangdong','yiwu','dongguan',
    'chengdu','tianjin','wuhan','nanjing','foshan','ningbo'
]
US_INDICATORS = [
    'united states','usa','u.s.a',
    ' al ',' ak ',' az ',' ar ',' ca ',' co ',' ct ',' de ',' fl ',
    ' ga ',' hi ',' id ',' il ',' in ',' ia ',' ks ',' ky ',' la ',
    ' me ',' md ',' ma ',' mi ',' mn ',' ms ',' mo ',' mt ',' ne ',
    ' nv ',' nh ',' nj ',' nm ',' ny ',' nc ',' nd ',' oh ',' ok ',
    ' or ',' pa ',' ri ',' sc ',' sd ',' tn ',' tx ',' ut ',' vt ',
    ' va ',' wa ',' wv ',' wi ',' wy '
]

# ── Colors ─────────────────────────────────────────────────────────────
BG       = '#0D1117'
SURFACE  = '#161B22'
BORDER   = '#30363D'
ACCENT   = '#F78166'
GREEN    = '#3FB950'
YELLOW   = '#D29922'
BLUE     = '#58A6FF'
TEXT     = '#E6EDF3'
MUTED    = '#8B949E'
RED      = '#FF7B72'

def load_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except:
        return default.copy() if isinstance(default, dict) else default

def save_json(path, data):
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)

# ══════════════════════════════════════════════════════════════════════
class ScraperApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Amazon Seller Lead Scraper')
        self.geometry('1100x720')
        self.minsize(900, 600)
        self.configure(bg=BG)
        self.resizable(True, True)

        self.settings  = load_json(SETTINGS, DEFAULT_SETTINGS)
        self.history   = load_json(HISTORY, [])
        self.driver    = None
        self.running   = False
        self.run_stats = {}

        self._build_ui()

    def _build_ui(self):
        # Header
        hdr = tk.Frame(self, bg=SURFACE, height=54)
        hdr.pack(fill='x', side='top')
        hdr.pack_propagate(False)
        tk.Label(hdr, text='⚡  AMAZON SELLER LEAD SCRAPER', bg=SURFACE, fg=ACCENT,
                 font=('Consolas', 16, 'bold')).pack(side='left', padx=20, pady=14)
        tk.Label(hdr, text='Amazon Lead Scraper v8', bg=SURFACE, fg=MUTED,
                 font=('Consolas', 10)).pack(side='left', pady=14)

        # Tab bar
        self.tab_bar = tk.Frame(self, bg=BG)
        self.tab_bar.pack(fill='x', side='top')
        self.pages = {}
        self.tab_btns = {}
        for name in ['🚀  Scraper', '⚙️  Settings', '📋  History']:
            key = name.split()[1] if len(name.split()) > 1 else name
            btn = tk.Button(self.tab_bar, text=name, bg=BG, fg=MUTED,
                            font=('Consolas', 10), bd=0, padx=20, pady=10,
                            cursor='hand2', relief='flat',
                            command=lambda k=key: self._switch_tab(k))
            btn.pack(side='left')
            self.tab_btns[key] = btn

        sep = tk.Frame(self, bg=BORDER, height=1)
        sep.pack(fill='x')

        # Pages container
        container = tk.Frame(self, bg=BG)
        container.pack(fill='both', expand=True)

        self.pages['Scraper']  = ScraperPage(container, self)
        self.pages['Settings'] = SettingsPage(container, self)
        self.pages['History']  = HistoryPage(container, self)

        for page in self.pages.values():
            page.place(relx=0, rely=0, relwidth=1, relheight=1)

        self._switch_tab('Scraper')

    def _switch_tab(self, key):
        for k, btn in self.tab_btns.items():
            btn.configure(fg=MUTED, bg=BG)
        self.tab_btns[key].configure(fg=ACCENT, bg=SURFACE)
        self.pages[key].lift()
        if key == 'History':
            self.pages['History'].refresh()

    def log(self, msg, color=TEXT):
        self.pages['Scraper'].log(msg, color)

    def on_closing(self):
        if self.running:
            if messagebox.askokcancel('Quit', 'Scraper is running. Stop and quit?'):
                self.running = False
                if self.driver:
                    try: self.driver.quit()
                    except: pass
                self.destroy()
        else:
            self.destroy()


# ══════════════════════════════════════════════════════════════════════
class ScraperPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self._build()

    def _build(self):
        # Left panel — inputs
        left = tk.Frame(self, bg=SURFACE, width=300)
        left.pack(side='left', fill='y', padx=(12,6), pady=12)
        left.pack_propagate(False)

        tk.Label(left, text='SCRAPER CONFIG', bg=SURFACE, fg=MUTED,
                 font=('Consolas', 9, 'bold')).pack(anchor='w', padx=16, pady=(16,4))

        # Reviews
        self._field(left, 'Max Reviews (<)', 'rev_var',
                    str(self.app.settings.get('max_reviews', 300)))
        # Pages
        self._field(left, 'Pages per Keyword', 'pages_var',
                    str(self.app.settings.get('max_pages', 4)))

        tk.Label(left, text='KEYWORDS  (one per line)', bg=SURFACE, fg=MUTED,
                 font=('Consolas', 9, 'bold')).pack(anchor='w', padx=16, pady=(12,4))

        self.kw_box = tk.Text(left, bg='#0D1117', fg=TEXT, insertbackground=TEXT,
                              font=('Consolas', 10), bd=0, relief='flat',
                              height=10, wrap='word')
        self.kw_box.pack(fill='x', padx=16, pady=(0,8))
        self.kw_box.insert('1.0', '\n'.join(self.app.settings.get('keywords', [])))

        tk.Frame(left, bg=BORDER, height=1).pack(fill='x', padx=16, pady=8)

        # Status label
        self.status_lbl = tk.Label(left, text='● IDLE', bg=SURFACE, fg=MUTED,
                                   font=('Consolas', 10, 'bold'))
        self.status_lbl.pack(anchor='w', padx=16, pady=4)

        # Stats
        self.stats_frame = tk.Frame(left, bg=SURFACE)
        self.stats_frame.pack(fill='x', padx=16, pady=4)
        self.stat_vars = {}
        for label in ['Checked', 'US Leads', 'Excluded (CN/HK/VN)', 'No Info', 'Other Country']:
            row = tk.Frame(self.stats_frame, bg=SURFACE)
            row.pack(fill='x', pady=1)
            tk.Label(row, text=label, bg=SURFACE, fg=MUTED,
                     font=('Consolas', 8)).pack(side='left')
            var = tk.StringVar(value='0')
            tk.Label(row, textvariable=var, bg=SURFACE, fg=TEXT,
                     font=('Consolas', 8, 'bold')).pack(side='right')
            self.stat_vars[label] = var

        tk.Frame(left, bg=BORDER, height=1).pack(fill='x', padx=16, pady=8)

        # Buttons
        self.start_btn = tk.Button(left, text='▶  START SCRAPER', bg=GREEN, fg='#000',
                                   font=('Consolas', 11, 'bold'), bd=0, pady=10,
                                   cursor='hand2', command=self._start)
        self.start_btn.pack(fill='x', padx=16, pady=4)

        self.stop_btn = tk.Button(left, text='■  STOP', bg=RED, fg='#000',
                                  font=('Consolas', 11, 'bold'), bd=0, pady=10,
                                  cursor='hand2', command=self._stop, state='disabled')
        self.stop_btn.pack(fill='x', padx=16, pady=4)

        self.copy_btn = tk.Button(left, text='📋  COPY LAST ERROR', bg=SURFACE, fg=MUTED,
                                  font=('Consolas', 9), bd=1, pady=6,
                                  cursor='hand2', command=self._copy_error,
                                  relief='flat', highlightbackground=BORDER)
        self.copy_btn.pack(fill='x', padx=16, pady=4)

        # Right panel — live log
        right = tk.Frame(self, bg=BG)
        right.pack(side='right', fill='both', expand=True, padx=(6,12), pady=12)

        tk.Label(right, text='LIVE LOG', bg=BG, fg=MUTED,
                 font=('Consolas', 9, 'bold')).pack(anchor='w', pady=(0,4))

        self.log_box = scrolledtext.ScrolledText(
            right, bg='#0D1117', fg=TEXT, insertbackground=TEXT,
            font=('Consolas', 10), bd=0, relief='flat', state='disabled',
            wrap='word'
        )
        self.log_box.pack(fill='both', expand=True)

        # Tag colors
        for tag, color in [('green', GREEN), ('red', RED), ('yellow', YELLOW),
                            ('blue', BLUE), ('muted', MUTED), ('accent', ACCENT)]:
            self.log_box.tag_config(tag, foreground=color)

        self.last_error = ''

    def _field(self, parent, label, attr, default):
        tk.Label(parent, text=label, bg=SURFACE, fg=MUTED,
                 font=('Consolas', 9)).pack(anchor='w', padx=16, pady=(8,2))
        var = tk.StringVar(value=default)
        setattr(self, attr, var)
        e = tk.Entry(parent, textvariable=var, bg='#0D1117', fg=TEXT,
                     insertbackground=TEXT, font=('Consolas', 11),
                     bd=0, relief='flat')
        e.pack(fill='x', padx=16, pady=(0,4))

    def log(self, msg, color=TEXT):
        tag_map = {GREEN:'green', RED:'red', YELLOW:'yellow',
                   BLUE:'blue', MUTED:'muted', ACCENT:'accent'}
        tag = tag_map.get(color, '')
        self.log_box.configure(state='normal')
        ts = datetime.now().strftime('%H:%M:%S')
        self.log_box.insert('end', f'[{ts}] {msg}\n', tag)
        self.log_box.see('end')
        self.log_box.configure(state='disabled')
        if 'error' in msg.lower() or 'Error' in msg:
            self.last_error = msg

    def _update_stat(self, key, val):
        if key in self.stat_vars:
            self.stat_vars[key].set(str(val))

    def _start(self):
        try:
            max_rev   = int(self.rev_var.get().strip())
            max_pages = int(self.pages_var.get().strip())
            keywords  = [k.strip() for k in self.kw_box.get('1.0','end').strip().split('\n') if k.strip()]
        except:
            messagebox.showerror('Error', 'Check your inputs — reviews and pages must be numbers.')
            return
        if not keywords:
            messagebox.showerror('Error', 'Add at least one keyword.')
            return

        self.app.running = True
        self.start_btn.configure(state='disabled')
        self.stop_btn.configure(state='normal')
        self.status_lbl.configure(text='● RUNNING', fg=GREEN)
        for v in self.stat_vars.values(): v.set('0')

        thread = threading.Thread(
            target=run_scraper,
            args=(self.app, keywords, max_rev, max_pages),
            daemon=True
        )
        thread.start()

    def _stop(self):
        self.app.running = False
        self.app.log('⚠ Stop requested — finishing current product...', YELLOW)
        self.stop_btn.configure(state='disabled')

    def _copy_error(self):
        if self.last_error:
            self.clipboard_clear()
            self.clipboard_append(self.last_error)
            self.copy_btn.configure(text='✓  Copied!')
            self.after(2000, lambda: self.copy_btn.configure(text='📋  COPY LAST ERROR'))
        else:
            messagebox.showinfo('No Error', 'No error to copy yet.')

    def scraper_done(self, stats):
        self.app.running = False
        self.start_btn.configure(state='normal')
        self.stop_btn.configure(state='disabled')
        self.status_lbl.configure(text='● DONE', fg=BLUE)
        for k, v in stats.items():
            self._update_stat(k, v)


# ══════════════════════════════════════════════════════════════════════
class SettingsPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self._build()

    def _build(self):
        tk.Label(self, text='DEFAULT SETTINGS', bg=BG, fg=MUTED,
                 font=('Consolas', 10, 'bold')).pack(anchor='w', padx=24, pady=(20,4))

        card = tk.Frame(self, bg=SURFACE)
        card.pack(fill='x', padx=24, pady=8)

        fields = [
            ('Default Max Reviews', 'max_reviews'),
            ('Default Max Pages',   'max_pages'),
        ]
        self.vars = {}
        for label, key in fields:
            row = tk.Frame(card, bg=SURFACE)
            row.pack(fill='x', padx=16, pady=8)
            tk.Label(row, text=label, bg=SURFACE, fg=TEXT,
                     font=('Consolas', 10), width=24, anchor='w').pack(side='left')
            var = tk.StringVar(value=str(self.app.settings.get(key, '')))
            self.vars[key] = var
            tk.Entry(row, textvariable=var, bg='#0D1117', fg=TEXT,
                     insertbackground=TEXT, font=('Consolas', 10),
                     bd=0, relief='flat', width=10).pack(side='left', padx=8)

        tk.Label(self, text='DEFAULT KEYWORDS', bg=BG, fg=MUTED,
                 font=('Consolas', 10, 'bold')).pack(anchor='w', padx=24, pady=(16,4))

        kw_card = tk.Frame(self, bg=SURFACE)
        kw_card.pack(fill='x', padx=24, pady=4)

        self.kw_box = tk.Text(kw_card, bg='#0D1117', fg=TEXT, insertbackground=TEXT,
                              font=('Consolas', 10), bd=0, relief='flat', height=8)
        self.kw_box.pack(fill='x', padx=16, pady=12)
        self.kw_box.insert('1.0', '\n'.join(self.app.settings.get('keywords', [])))

        tk.Button(self, text='SAVE SETTINGS', bg=ACCENT, fg='#000',
                  font=('Consolas', 11, 'bold'), bd=0, pady=10,
                  cursor='hand2', command=self._save).pack(padx=24, pady=16, anchor='w')

    def _save(self):
        try:
            s = self.app.settings
            s['max_reviews'] = int(self.vars['max_reviews'].get())
            s['max_pages']   = int(self.vars['max_pages'].get())
            s['keywords']    = [k.strip() for k in self.kw_box.get('1.0','end').strip().split('\n') if k.strip()]
            save_json(SETTINGS, s)
            messagebox.showinfo('Saved', 'Settings saved successfully.')
        except:
            messagebox.showerror('Error', 'Check inputs — reviews and pages must be numbers.')


# ══════════════════════════════════════════════════════════════════════
class HistoryPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self._build()

    def _build(self):
        tk.Label(self, text='PAST RUNS', bg=BG, fg=MUTED,
                 font=('Consolas', 10, 'bold')).pack(anchor='w', padx=24, pady=(20,8))

        cols = ('Date', 'Keywords', 'Pages', 'US Leads', 'Excluded', 'File')
        self.tree = ttk.Treeview(self, columns=cols, show='headings', height=20)
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('Treeview', background=SURFACE, foreground=TEXT,
                        fieldbackground=SURFACE, font=('Consolas', 9))
        style.configure('Treeview.Heading', background=BORDER, foreground=MUTED,
                        font=('Consolas', 9, 'bold'))

        widths = [130, 250, 60, 80, 80, 200]
        for col, w in zip(cols, widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w)

        self.tree.pack(fill='both', expand=True, padx=24, pady=4)

        tk.Button(self, text='CLEAR HISTORY', bg=SURFACE, fg=RED,
                  font=('Consolas', 9), bd=0, pady=6, cursor='hand2',
                  command=self._clear).pack(anchor='w', padx=24, pady=8)

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for run in reversed(self.app.history):
            self.tree.insert('', 'end', values=(
                run.get('date',''),
                ', '.join(run.get('keywords',[]))[:40],
                run.get('pages',''),
                run.get('us_leads',''),
                run.get('excluded',''),
                run.get('file','')
            ))

    def _clear(self):
        if messagebox.askyesno('Clear', 'Clear all history?'):
            self.app.history = []
            save_json(HISTORY, [])
            self.refresh()


# ══════════════════════════════════════════════════════════════════════
# SCRAPER ENGINE
# ══════════════════════════════════════════════════════════════════════

def parse_review_count(text):
    text = text.strip().strip('()').replace(',','')
    m = re.match(r'([\d\.]+)([KkMm]?)', text)
    if not m: return None
    num = float(m.group(1))
    suffix = m.group(2).upper()
    if suffix == 'K': num *= 1000
    if suffix == 'M': num *= 1000000
    return int(num)

def is_excluded(text):
    t = text.lower()
    return any(c in t for c in EXCLUDE_COUNTRIES)

def is_us(text):
    t = ' ' + text.lower() + ' '
    if any(i in t for i in US_INDICATORS): return True
    return bool(re.search(r'\b\d{5}(?:-\d{4})?\b', text))

def set_us_location(driver, log):
    log('Setting US location (ZIP 10001)...', YELLOW)
    driver.get('https://www.amazon.com')
    time.sleep(2)
    techniques = [
        lambda: (
            driver.find_element(By.CSS_SELECTOR, '#nav-global-location-popover-link').click(),
            time.sleep(2),
            driver.find_element(By.CSS_SELECTOR, '#GLUXZipUpdateInput').clear(),
            driver.find_element(By.CSS_SELECTOR, '#GLUXZipUpdateInput').send_keys('10001'),
            time.sleep(0.5),
            driver.find_element(By.CSS_SELECTOR, '#GLUXZipUpdate input[type=submit]').click(),
            time.sleep(2)
        ),
        lambda: (
            driver.find_element(By.XPATH, "//*[contains(text(),'Change Address')]").click(),
            time.sleep(2),
            driver.find_element(By.CSS_SELECTOR, '#GLUXZipUpdateInput').send_keys('10001'),
            time.sleep(0.5),
            driver.find_element(By.CSS_SELECTOR, 'input.a-button-input[type=submit]').click(),
            time.sleep(2)
        ),
        lambda: (
            driver.execute_script("document.cookie='x-amz-zip-code=10001;path=/;domain=.amazon.com'"),
            driver.refresh(),
            time.sleep(3)
        ),
        lambda: driver.get('https://www.amazon.com/gp/cart/view.html?zip=10001')
    ]
    for i, t in enumerate(techniques):
        try:
            t()
            time.sleep(3)
            page = driver.find_element(By.TAG_NAME, 'body').text
            if '10001' in page or 'New York' in page:
                log(f'✓ US location set (technique {i+1})', GREEN)
                return
        except:
            driver.get('https://www.amazon.com')
            time.sleep(2)
    log('⚠ Auto-location failed — set ZIP 10001 manually in Chrome window', YELLOW)

def get_brand(driver):
    for sel in ['#bylineInfo','#brand','a#brand','.po-brand .a-span9 span']:
        try:
            t = driver.find_element(By.CSS_SELECTOR, sel).text
            t = t.replace('Brand:','').replace('Visit the','').replace('Store','').strip()
            if t: return t
        except: continue
    return 'Unknown'

def get_seller_url(driver):
    for sel in ['#sellerProfileTriggerId','#merchant-info a','a[href*="seller="]','#tabular-buybox a[href*="seller"]']:
        try:
            href = driver.find_element(By.CSS_SELECTOR, sel).get_attribute('href')
            if href: return ('https://www.amazon.com' + href) if href.startswith('/') else href
        except: continue
    return None

def get_seller_details(driver):
    result = {'seller_name':'','business_name':'','address':'','country':''}
    try:
        body = driver.find_element(By.TAG_NAME, 'body').text
        try:
            result['seller_name'] = driver.find_element(By.CSS_SELECTOR,'h1,#sellerName').text.strip()[:100]
        except: pass
        m = re.search(r'Detailed Seller Information([\s\S]{20,800}?)(?=\n{3,}|Back to top|Customer service|\Z)', body, re.IGNORECASE)
        if m:
            block = m.group(1).strip()
            mn = re.search(r'Business Name[:\s]+([^\n]{2,100})', block, re.IGNORECASE)
            if mn: result['business_name'] = mn.group(1).strip()
            ma = re.search(r'Business Address[:\s]+([\s\S]{5,300}?)(?=\n{2,}|Business Name|Registered|Legal|\Z)', block, re.IGNORECASE)
            if ma: result['address'] = ' '.join(ma.group(1).split())[:250]
            else:
                mz = re.search(r'(\d+[\w\s,\.]+\d{5}(?:-\d{4})?)', block)
                if mz: result['address'] = mz.group(1).strip()[:250]
            full = block.lower()
            if any(x in full for x in ['china','shenzhen','guangzhou','hong kong','guangdong']): result['country']='China/HK'
            elif any(x in full for x in ['vietnam','viet nam']): result['country']='Vietnam'
            elif any(x in full for x in ['japan']): result['country']='Japan'
            elif is_us(block): result['country']='USA'
            else: result['country']='Other'
    except: pass
    return result

def scan_page(driver, page_url, max_reviews, log):
    driver.get(page_url)
    time.sleep(2.5)
    driver.execute_script('window.scrollTo(0, document.body.scrollHeight);')
    time.sleep(1.5)
    driver.execute_script('window.scrollTo(0, 0);')
    time.sleep(0.5)

    cards = driver.find_elements(By.CSS_SELECTOR, 'div[data-component-type="s-search-result"]')
    log(f'  {len(cards)} products on page — reading reviews...', MUTED)

    shortlist = []
    skipped = 0

    for card in cards:
        try:
            title = card.find_element(By.CSS_SELECTOR, 'h2 span').text.strip()[:70]
            if not title: continue
            href = card.find_element(By.CSS_SELECTOR, 'a.a-link-normal.s-no-outline').get_attribute('href')
            if not href or '/dp/' not in href: continue
            url = href.split('?')[0]
            rc = None
            try:
                el = card.find_element(By.CSS_SELECTOR, 'span.a-size-mini.s-underline-text')
                rc = parse_review_count(el.text)
            except: pass
            if rc is None: rc = 0
            if rc >= max_reviews:
                skipped += 1
                continue
            shortlist.append({'title': title, 'url': url, 'reviews': rc})
        except: continue

    log(f'  ✓ {len(shortlist)} qualify (<{max_reviews}) | {skipped} skipped (300+)', GREEN if shortlist else YELLOW)
    if shortlist:
        log('  Saved to memory:', MUTED)
        for i, p in enumerate(shortlist):
            log(f'    {i+1:>2}. [{p["reviews"]:>5} reviews] {p["title"]}', BLUE)
    return shortlist

def run_scraper(app, keywords, max_reviews, max_pages):
    log = app.log
    scraper_page = app.pages['Scraper']
    stats = {'Checked':0,'US Leads':0,'Excluded (CN/HK/VN)':0,'No Info':0,'Other Country':0}

    # Setup Excel
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    out_file = DESKTOP / f'amazon_leads_{ts}.xlsx'
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'US Leads'
    headers = ['Product Link','Brand Name','Seller Name','Business Name','Business Address','Country']
    ws.append(headers)
    for cell in ws[1]: cell.font = openpyxl.styles.Font(bold=True)
    ws2 = wb.create_sheet('Other Country Leads')
    ws2.append(headers)
    for cell in ws2[1]: cell.font = openpyxl.styles.Font(bold=True)
    wb.save(out_file)

    # Launch browser
    log('Launching Chrome browser...', YELLOW)
    options = Options()
    options.add_argument('--start-maximized')
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_experimental_option('excludeSwitches', ['enable-automation'])
    options.add_experimental_option('useAutomationExtension', False)
    try:
        driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        app.driver = driver
    except Exception as e:
        log(f'ERROR launching Chrome: {e}', RED)
        scraper_page.scraper_done(stats)
        return

    set_us_location(driver, log)

    try:
        for keyword in keywords:
            if not app.running: break
            log(f'\n{"="*50}', MUTED)
            log(f'KEYWORD: {keyword.upper()}', ACCENT)
            log(f'{"="*50}', MUTED)

            kw_stats = {'checked':0,'excluded':0,'no_info':0,'other':0,'us':0}

            for page_num in range(1, max_pages + 1):
                if not app.running: break
                log(f'\n── Page {page_num} of {max_pages} ──', MUTED)
                page_url = f"https://www.amazon.com/s?k={keyword.replace(' ', '+')}&page={page_num}"
                shortlist = scan_page(driver, page_url, max_reviews, log)

                if not shortlist:
                    log('  No qualifying products', YELLOW)
                    continue

                log(f'\n  Visiting {len(shortlist)} qualifying products...', TEXT)

                for idx, product in enumerate(shortlist):
                    if not app.running: break
                    title = product['title']
                    url   = product['url']
                    reviews = product['reviews']
                    kw_stats['checked'] += 1
                    stats['Checked'] += 1
                    scraper_page._update_stat('Checked', stats['Checked'])

                    log(f'\n  [{idx+1}/{len(shortlist)}] {title}', TEXT)
                    log(f'  Reviews: {reviews}', MUTED)

                    driver.get(url)
                    time.sleep(2)

                    brand = get_brand(driver)
                    log(f'  Brand: {brand}', MUTED)

                    seller_url = get_seller_url(driver)
                    if not seller_url:
                        log('  No seller link — saving as no-info', YELLOW)
                        ws.append([url, brand, 'No Seller Details', '', '', ''])
                        wb.save(out_file)
                        kw_stats['no_info'] += 1
                        stats['No Info'] += 1
                        scraper_page._update_stat('No Info', stats['No Info'])
                        continue

                    driver.get(seller_url)
                    time.sleep(2)

                    info = get_seller_details(driver)
                    log(f'  Seller : {info["seller_name"]}', MUTED)
                    log(f'  Biz    : {info["business_name"]}', MUTED)
                    log(f'  Address: {info["address"][:60]}', MUTED)
                    log(f'  Country: {info["country"]}', MUTED)

                    combined = f'{info["address"]} {info["business_name"]} {info["seller_name"]}'

                    if not info['address'] and not info['business_name']:
                        log('  No seller details — saving as no-info', YELLOW)
                        ws.append([url, brand, 'No Seller Details', '', '', ''])
                        wb.save(out_file)
                        kw_stats['no_info'] += 1
                        stats['No Info'] += 1
                        scraper_page._update_stat('No Info', stats['No Info'])
                        continue

                    if is_excluded(combined):
                        log('  EXCLUDED — China/HK/VN/JP', RED)
                        kw_stats['excluded'] += 1
                        stats['Excluded (CN/HK/VN)'] += 1
                        scraper_page._update_stat('Excluded (CN/HK/VN)', stats['Excluded (CN/HK/VN)'])
                        continue

                    if is_us(combined):
                        row = [url, brand, info['seller_name'], info['business_name'], info['address'], 'USA']
                        ws.append(row)
                        wb.save(out_file)
                        kw_stats['us'] += 1
                        stats['US Leads'] += 1
                        scraper_page._update_stat('US Leads', stats['US Leads'])
                        log(f'  ✅ US LEAD SAVED | Total: {stats["US Leads"]}', GREEN)
                        time.sleep(1)
                        continue

                    row = [url, brand, info['seller_name'], info['business_name'], info['address'], info['country'] or 'Other']
                    ws2.append(row)
                    wb.save(out_file)
                    kw_stats['other'] += 1
                    stats['Other Country'] += 1
                    scraper_page._update_stat('Other Country', stats['Other Country'])
                    log('  OTHER COUNTRY — saved to tab 2', YELLOW)
                    time.sleep(1)

                time.sleep(1.5)

            log(f'\n{"="*50}', MUTED)
            log(f'SUMMARY: {keyword.upper()}', ACCENT)
            log(f'  a) Visited        : {kw_stats["checked"]}', TEXT)
            log(f'  b) CN/HK/VN/JP    : {kw_stats["excluded"]}', RED)
            log(f'  c) No info        : {kw_stats["no_info"]}', YELLOW)
            log(f'  d) Other country  : {kw_stats["other"]}', YELLOW)
            log(f'  e) US leads saved : {kw_stats["us"]}', GREEN)
            log(f'{"="*50}', MUTED)

    except Exception as e:
        log(f'ERROR: {e}', RED)
    finally:
        try: driver.quit()
        except: pass

        # Format Excel
        for sheet in [ws, ws2]:
            for col in sheet.columns:
                w = max((len(str(c.value or '')) for c in col), default=10)
                sheet.column_dimensions[col[0].column_letter].width = min(w+4, 80)
        wb.save(out_file)

        # Save history
        app.history.append({
            'date': datetime.now().strftime('%Y-%m-%d %H:%M'),
            'keywords': keywords,
            'pages': max_pages,
            'us_leads': stats['US Leads'],
            'excluded': stats['Excluded (CN/HK/VN)'],
            'file': str(out_file)
        })
        save_json(HISTORY, app.history)

        log(f'\n🏁 DONE — {stats["US Leads"]} US leads saved to Desktop', GREEN)
        log(f'File: {out_file.name}', BLUE)
        scraper_page.scraper_done(stats)


# ── Entry point ────────────────────────────────────────────────────────
if __name__ == '__main__':
    app = ScraperApp()
    app.protocol('WM_DELETE_WINDOW', app.on_closing)
    app.mainloop()
