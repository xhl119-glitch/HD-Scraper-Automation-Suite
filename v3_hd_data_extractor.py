"""
HomeDepot Scraper V32 - Loop Mode & Auto-Timestamp
Features:
1. LOOP MODE: After finishing a batch, ask to continue or exit.
2. DYNAMIC FILENAME: Generates a new CSV with timestamp for every batch.
3. Inherits all V30 features (Auto-Restart, Anti-Oops, High-Res Images).
"""

import undetected_chromedriver as uc
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
import time
import random
import re
import pandas as pd
import json
import sys
import os

# ---------------- CONFIG ----------------
HEADLESS = False
DEFAULT_INPUT_FILE = "urls.txt"
FAILED_OUT = "failed.txt"
RESTART_EVERY = 10  # 每爬多少个商品主动重启一次
# ----------------------------------------

class OopsException(Exception):
    """自定义异常：当检测到 Oops 时抛出"""
    pass

def load_urls(filename):
    """读取指定的 URL 文件"""
    if not os.path.exists(filename):
        print(f"[ERR] File not found: {filename}")
        return []
    try:
        with open(filename, "r", encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip()]
    except Exception as e:
        print(f"[ERR] Error reading file: {e}")
        return []

def extract_product_id(url):
    try:
        m = re.search(r'/(\d+)(?:/|\?|$)', url)
        if m: return m.group(1)
    except:
        pass
    return "unknown"

def convert_to_high_res(img_url):
    if not img_url: return ""
    clean_url = img_url.split('?')[0]
    clean_url = re.sub(r'/\d{3}/', '/1000/', clean_url)
    clean_url = re.sub(r'_(\d{3,4})\.(jpg|jpeg|png)$', r'_1000.\2', clean_url)
    return clean_url

def init_driver():
    """初始化浏览器的辅助函数"""
    print("[SYSTEM] Launching new Chrome instance...")
    options = uc.ChromeOptions()
    options.add_argument("--disable-popup-blocking")
    driver = uc.Chrome(options=options, use_subprocess=True, headless=HEADLESS)
    driver.set_window_size(1280, 900)

    # 预热
    try:
        driver.get("https://www.homedepot.com/")
        time.sleep(3)
    except:
        pass
    return driver

def click_to_expand_details(driver):
    driver.execute_script("window.scrollTo(0, 500);")
    time.sleep(1)
    targets = [
        "//*[@id='product-section-description']",
        "//h2[contains(text(), 'Product Details')]",
        "//div[contains(text(), 'Product Details')]",
        "//button[contains(., 'Product Details')]",
        "//span[contains(text(), 'About This Product')]",
        "//button[contains(., 'See More')]"
    ]
    for xpath in targets:
        try:
            elements = driver.find_elements(By.XPATH, xpath)
            for el in elements:
                if el.is_displayed():
                    driver.execute_script("arguments[0].click();", el)
                    time.sleep(0.5)
        except:
            continue
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight / 2);")
    time.sleep(2)

def parse_full_text_logistics(full_text):
    inventory = ""
    date = ""
    clean_text = " ".join(full_text.split())
    inv_pattern = r'(\d+\s+in\s+stock|Out\s+of\s+stock|Limited\s+stock|In\s+Stock)'
    inv_match = re.search(inv_pattern, clean_text, re.IGNORECASE)
    if inv_match:
        inventory = inv_match.group(1)
    elif "pickup" in clean_text.lower() and "unavailable" not in clean_text.lower():
        inventory = "In Stock (Store)"
    date_pattern = r'(?:Get it by|Delivers|Arrives|Delivery)\s+((?:Tomorrow|Today|(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)?\D{0,2}(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d+))'
    date_match = re.search(date_pattern, clean_text, re.IGNORECASE)
    if date_match: date = date_match.group(1).strip()
    return inventory, date

def process_url(driver, url):
    """处理单个 URL"""
    pid = extract_product_id(url)
    print(f"\n[START] Navigating to {pid}...")

    try:
        driver.get(url)
    except Exception as e:
        print(f"[ERR] Navigation error: {e}")
        return None, "Navigation Error"

    # 等待与检测
    max_wait = 0
    while True:
        time.sleep(3)
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        text = soup.get_text()

        # 1. 检测 Oops -> 抛出异常重启
        if "Oops!!" in text or "Access Denied" in text or "Access to this page has been denied" in text:
            print(f"[BLOCKED] Detected 'Oops' page for {pid}!")
            raise OopsException("Oops Page Detected")

        # 2. 检测商品下架
        if "product you are trying to view is not currently available" in text:
            print(f"[SKIP] {pid} - Product Not Available.")
            return None, "Unavailable"

        # 3. 检测加载成功
        has_h1 = soup.find('h1') is not None
        if has_h1: break

        print(f"[LOADING] {pid} - Waiting...")
        time.sleep(4)
        max_wait += 1
        if max_wait > 6:
            print(f"[TIMEOUT] {pid} - Page load timeout.")
            return None, "Timeout"

    click_to_expand_details(driver)
    print(f"[SUCCESS] Parsing data for {pid}...")

    soup = BeautifulSoup(driver.page_source, 'html.parser')
    body_text = driver.find_element(By.TAG_NAME, "body").text

    item = {
        "url": url, "product_id": pid, "title": "", "price": "", "inventory": "", "delivery_date": "",
        "Main Image 1": "", "Main Image 2": "", "Main Image 3": "", "Main Image 4": "", "Main Image 5": "",
        "about": ""
    }

    raw_images = []
    scripts = soup.find_all('script', type='application/ld+json')
    for script in scripts:
        try:
            js = json.loads(script.string)
            if isinstance(js, list): js = js[0]
            if js.get('@type') == 'Product':
                item['title'] = js.get('name', '')
                item['about'] = js.get('description', '')
                offers = js.get('offers', {})
                if isinstance(offers, list): offers = offers[0]
                item['price'] = str(offers.get('price', ''))
                imgs = js.get('image', [])
                if isinstance(imgs, str):
                    raw_images.append(imgs)
                elif isinstance(imgs, list):
                    raw_images.extend(imgs)
                break
        except:
            pass

    if not raw_images:
        img_tags = soup.select('div[data-testid="media-gallery"] img, .mediagallery img')
        for img in img_tags:
            src = img.get('src', '')
            if 'http' in src: raw_images.append(src)

    high_res_images = []
    seen_img = set()
    for img_url in raw_images:
        hd_url = convert_to_high_res(img_url)
        if hd_url and hd_url not in seen_img:
            high_res_images.append(hd_url)
            seen_img.add(hd_url)

    for i in range(5):
        item[f"Main Image {i + 1}"] = high_res_images[i] if i < len(high_res_images) else ""

    if len(item['about']) < 20:
        desc_div = soup.select_one('#product-section-description, .product-description')
        if desc_div: item['about'] = desc_div.get_text(separator=' ', strip=True)

    inv, date = parse_full_text_logistics(body_text)
    item['inventory'] = inv
    item['delivery_date'] = date

    if not item['price']:
        el = soup.select_one('.price-format__large, .price-format__main-price')
        if el: item['price'] = el.get_text(strip=True).replace('$', '')
    if not item['title']:
        h1 = soup.find('h1')
        if h1: item['title'] = h1.get_text(strip=True)

    if item['title']:
        print(f"[OK] {pid} | ${item['price']} | Images: {len(high_res_images)}")
        return item, "Success"
    else:
        return None, "Extraction Failed"

def run_batch_task(driver, input_file):
    """
    运行一次批量抓取任务
    Returns: driver (因为driver可能会在过程中重启，需要返回最新的实例)
    """
    urls = load_urls(input_file)
    if not urls:
        print("[WARN] No URLs loaded. Returning...")
        return driver

    # --- 自动生成带时间戳的文件名 ---
    current_time = time.strftime("%Y%m%d_%H%M%S")
    csv_out_filename = f"homedepot_data_{current_time}.csv"

    print(f"\n{'='*60}")
    print(f"[TASK] Starting Batch: {len(urls)} URLs")
    print(f"[INPUT] Reading from: {input_file}")
    print(f"[OUTPUT] Will save to: {csv_out_filename}")
    print(f"{'='*60}\n")

    results = []
    failed = []
    processed_count = 0

    i = 0
    while i < len(urls):
        url = urls[i]

        # 主动重启机制
        if processed_count > 0 and processed_count % RESTART_EVERY == 0:
            print(f"[MAINTENANCE] Restarting browser after {processed_count} items...")
            try:
                driver.quit()
            except:
                pass
            time.sleep(5)
            driver = init_driver()

        try:
            item, status = process_url(driver, url)

            if status == "Success":
                results.append(item)
            elif status == "Unavailable":
                failed.append(url + " (Unavailable)")
            elif status == "Extraction Failed":
                failed.append(url + " (Extraction Failed)")

            processed_count += 1
            i += 1
            # 随机等待
            time.sleep(random.uniform(4, 7))

        except OopsException:
            # 被动重启机制 (Oops)
            print("[ALERT] Encountered Oops! Restarting...")
            try:
                driver.quit()
            except:
                pass
            print("[WAIT] Cooling down for 10 seconds...")
            time.sleep(10)
            driver = init_driver()
            print(f"[RETRY] Retrying {url}...")
            # 不增加 i，重试当前 URL
            continue

        except Exception as e:
            print(f"[FATAL] Unknown error: {e}")
            failed.append(url)
            i += 1

    # 保存结果
    print(f"\n[INFO] Saving batch data to {csv_out_filename}...")
    if results:
        df = pd.DataFrame(results)
        try:
            df.to_csv(csv_out_filename, index=False, encoding='utf-8-sig')
            print(f"[DONE] File created: {csv_out_filename}")
        except Exception as e:
            print(f"[ERR] Save failed: {e}")
            df.to_csv(f"backup_{current_time}.csv", index=False, encoding='utf-8-sig')
    else:
        print("[WARN] No valid data extracted in this batch.")

    if failed:
        with open(FAILED_OUT, "a") as f:
            f.write(f"\n--- Batch {current_time} ---\n")
            f.write("\n".join(failed))

    return driver

def main():
    print("=== HD Scraper V32 (Multi-Task Loop Mode) ===")

    # 1. 启动浏览器 (只启动一次，除非中途报错重启)
    driver = init_driver()

    try:
        while True:
            # --- 交互阶段 ---
            print("\n" + "-"*50)
            user_input_file = input(f"请输入URL文件名 (直接回车默认使用 '{DEFAULT_INPUT_FILE}'): ").strip()
            target_file = user_input_file if user_input_file else DEFAULT_INPUT_FILE

            # --- 执行任务 ---
            # 注意：driver 可能会在函数内部更新，所以要重新赋值
            driver = run_batch_task(driver, target_file)

            # --- 结束询问 ---
            print("-" * 50)
            choice = input("本批次完成。是否继续处理其他文件/更新后的文件？(y/n): ").strip().lower()
            if choice != 'y':
                print("用户选择结束。正在退出...")
                break
            else:
                print("准备下一轮... (你现在可以去更新 urls.txt 文件了)")
                time.sleep(1)

    except KeyboardInterrupt:
        print("\n用户强制停止。")
    finally:
        try:
            driver.quit()
        except:
            pass
        # 强制结束
        try:
            sys.exit(0)
        except:
            os._exit(0)

if __name__ == "__main__":
    main()