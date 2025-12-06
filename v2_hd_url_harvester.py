"""
Script: HD Scraper (Price Filter 10-120 + TXT Output + Loop Mode)
功能:
1. 提取 Home Depot 指定类目页面产品。
2. 价格过滤: 只保存价格在 $10 - $120 之间的产品。
3. 智能关联: 通过链接向上查找最近的价格标签，确保价格匹配准确。
4. 去重: 基于 Internet ID 去重。
5. 输出: 保存为 .txt 文件。
6. 循环模式: 完成一次后可选择继续抓取其他链接。
"""

import undetected_chromedriver as uc
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import os
import sys
import re

# ---------------- 配置区域 ----------------

# 价格区间
MIN_PRICE = 10.0
MAX_PRICE = 120.0

# ----------------------------------------

def init_driver():
    print("   [系统] 正在启动浏览器，请稍候...")
    options = uc.ChromeOptions()
    options.add_argument("--disable-popup-blocking")
    options.add_argument("--blink-settings=imagesEnabled=true")
    options.add_argument("--disable-blink-features=AutomationControlled")

    driver = uc.Chrome(options=options, use_subprocess=True)
    driver.set_window_size(1400, 1000)
    return driver


def extract_internet_id(url):
    """从URL提取唯一ID用于去重"""
    try:
        clean = url.split("?")[0]
        # 匹配 URL 结尾的数字 ID
        match = re.findall(r'/(\d{6,})', clean)
        if match:
            return match[-1]
        return clean
    except:
        return url


def clean_url(href):
    """补全和清洗URL"""
    if not href: return ""
    base = "https://www.homedepot.com"
    full_url = base + href if not href.startswith("http") else href
    if "?" in full_url:
        full_url = full_url.split("?")[0]
    return full_url


def parse_price_text(text):
    """
    从文本中解析价格
    支持格式: '$19.97', '$ 19 97', '$19'
    """
    if not text: return 0.0
    try:
        # 1. 尝试匹配分段价格 "$ 19 97" (HD 常见格式)
        match_split = re.search(r'\$\s*(\d+)\s+(\d{2})(?!\d)', text)
        if match_split:
            return float(f"{match_split.group(1)}.{match_split.group(2)}")

        # 2. 尝试标准匹配 "$19.97"
        clean_text = text.replace(" ", "")
        match_std = re.search(r'\$(\d+(?:\.\d+)?)', clean_text)
        if match_std:
            return float(match_std.group(1))

    except:
        pass
    return 0.0


def find_price_for_link(link_element):
    """
    核心逻辑：从链接(a标签)开始，逐级向上找父元素，
    直到在父元素的文本中发现 '$' 符号，提取该价格。
    限制向上查找 4 层，防止找到别人的价格。
    """
    current = link_element
    found_price = 0.0

    # 向上找 4 层 (通常卡片容器在 2-3 层之上)
    for _ in range(4):
        if not current: break
        parent = current.find_parent()
        if not parent: break

        # 获取父元素文本
        text = parent.get_text(separator=" ", strip=True)
        if "$" in text:
            # 解析价格
            p = parse_price_text(text)
            if p > 0:
                found_price = p
                break  # 找到了最近的价格，停止

        current = parent

    return found_price


def save_list_to_txt(url_list, filename):
    """批量追加保存到 TXT"""
    mode = "a" if os.path.exists(filename) else "w"
    try:
        with open(filename, mode, encoding="utf-8") as f:
            for url in url_list:
                f.write(url + "\n")
    except Exception as e:
        print(f"[ERR] 写入TXT失败: {e}")


def scroll_page(driver):
    print("   [系统] 正在滚动页面加载价格...")
    last_height = driver.execute_script("return document.body.scrollHeight")
    steps = 5
    for i in range(1, steps + 1):
        driver.execute_script(f"window.scrollTo(0, {last_height * i / steps});")
        time.sleep(0.6)
    time.sleep(1.5)
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(1)


def scrape_with_price_filter(driver, category_url, target_pages, save_file):
    total_saved = 0
    join_char = "&" if "?" in category_url else "?"

    print(f"[{time.strftime('%H:%M:%S')}] 开始任务")
    print(f"目标页数: {target_pages}")
    print(f"价格区间: ${MIN_PRICE} - ${MAX_PRICE}")
    print(f"保存文件: {save_file}")
    print("-" * 60)

    for page in range(1, target_pages + 1):
        offset = (page - 1) * 24
        current_page_url = f"{category_url}{join_char}Nao={offset}".replace("&&", "&")

        print(f"\n[PAGE] 第 {page}/{target_pages} 页 (Offset {offset})...")

        try:
            driver.get(current_page_url)

            # 等待价格出现
            try:
                WebDriverWait(driver, 15).until(
                    lambda d: "$" in d.find_element(By.TAG_NAME, "body").text
                )
            except:
                print("[WARN] 页面加载缓慢或无价格显示...")

            scroll_page(driver)

            soup = BeautifulSoup(driver.page_source, 'html.parser')

            # --- 提取与过滤逻辑 ---

            # 1. 找到所有产品链接
            raw_links = soup.select("a[href*='/p/']")

            page_valid_urls = []
            seen_ids = set()

            print(f"   [分析] 页面共有 {len(raw_links)} 个链接，正在匹配价格并过滤...")

            for link in raw_links:
                href = link.get('href')
                if not href or "javascript" in href: continue

                full_url = clean_url(href)
                internet_id = extract_internet_id(full_url)

                # ID 去重
                if internet_id in seen_ids:
                    continue

                # --- 智能查找价格 ---
                price = find_price_for_link(link)

                # --- 价格过滤 ---
                if price > 0:
                    if MIN_PRICE <= price <= MAX_PRICE:
                        seen_ids.add(internet_id)
                        page_valid_urls.append(full_url)
                    else:
                        pass # 价格不符
                else:
                    pass # 无价格

            # 保存本页
            count = len(page_valid_urls)
            if count > 0:
                save_list_to_txt(page_valid_urls, save_file)
                total_saved += count
                print(f"[SUCCESS] 第 {page} 页完成: {count} 个产品符合价格区间 (${MIN_PRICE}-${MAX_PRICE})。")
            else:
                print(f"[WARN] 第 {page} 页没有符合条件的产品。")

        except Exception as e:
            print(f"\n[ERR] 页面 {page} 出错: {e}")
            break

    print(f"\n[DONE] 本次任务结束。共保存 {total_saved} 条链接。")
    print(f"文件位置: {os.path.abspath(save_file)}")


def main():
    print("=== HD Scraper (Multi-Task Mode) ===")

    # 1. 启动浏览器 (只启动一次，循环复用)
    driver = init_driver()

    try:
        while True:
            # --- 输入阶段 ---
            print("\n" + "="*40)
            print(">>> 新的任务")
            url = input("请输入类目 URL (输入 q 或 exit 退出): ").strip()

            if url.lower() in ['q', 'exit', 'quit']:
                print("正在退出程序...")
                break

            if not url or "homedepot" not in url:
                print("[ERR] URL 无效，必须包含 homedepot.com")
                continue

            try:
                pages_input = input("请输入页数 (默认 1): ").strip()
                pages = int(pages_input) if pages_input else 1
            except:
                pages = 1

            # --- 生成文件名 (每次任务生成独立文件，防止混淆) ---
            # 如果你想所有任务都存在一个文件，可以把这行移到 while 循环外面
            current_time = time.strftime("%Y%m%d_%H%M%S")
            batch_file = f"hd_urls_{current_time}.txt"

            # --- 执行抓取 ---
            scrape_with_price_filter(driver, url, pages, batch_file)

            # --- 询问是否继续 ---
            print("-" * 40)
            cont = input("当前任务完成。是否继续抓取其他链接？(y/n): ").strip().lower()
            if cont != 'y':
                print("用户选择结束，程序关闭。")
                break
            else:
                print("准备开始下一项任务...")

    except KeyboardInterrupt:
        print("\n用户强制停止。")
    finally:
        # 清理资源
        try:
            driver.quit()
        except:
            pass
        # 强制结束所有进程，防止 uc 残留
        os._exit(0)


if __name__ == "__main__":
    main()