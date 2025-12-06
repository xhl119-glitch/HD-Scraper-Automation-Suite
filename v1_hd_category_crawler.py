"""
Script 1: HomeDepot Leaf Category Crawler (Clean URLs)
Version: V31_NoSort_FIXED2
彻底修复 WinError 6 错误。
"""

# =========================================================
#           FIX: Block UC __del__() Auto Quit Error
# =========================================================
import undetected_chromedriver as uc
if hasattr(uc.Chrome, "__del__"):
    try:
        uc.Chrome.__del__ = lambda self: None
    except:
        pass
# =========================================================

from bs4 import BeautifulSoup
import time
import pandas as pd


OUTPUT_CSV = "hd_leaf_categories.csv"
SITEMAP_URL = "https://www.homedepot.com/c/site_map"


def init_driver():
    options = uc.ChromeOptions()
    options.add_argument("--disable-popup-blocking")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    # 不使用 use_subprocess → 更稳定
    driver = uc.Chrome(options=options)
    return driver


def main():
    driver = init_driver()
    print("[INIT] Starting Leaf Category Crawler (No Sorting)...")
    print(f"[TARGET] {SITEMAP_URL}")

    valid_links = []
    seen_urls = set()

    try:
        driver.get(SITEMAP_URL)
        time.sleep(8)

        soup = BeautifulSoup(driver.page_source, 'html.parser')
        anchors = soup.find_all('a', href=True)
        print(f"[INFO] Found {len(anchors)} total links. Filtering for leaf nodes...")

        for a in anchors:
            href = a['href']
            text = a.get_text(strip=True)

            if "/b/" in href and "N-" in href:

                if not href.startswith("http"):
                    full_url = "https://www.homedepot.com" + href
                else:
                    full_url = href

                clean_url = full_url.split('?')[0]

                if clean_url not in seen_urls:
                    valid_links.append({
                        "Category Name": text,
                        "Leaf URL": clean_url
                    })
                    seen_urls.add(clean_url)

        print(f"[SUCCESS] Extracted {len(valid_links)} unique leaf categories.")

        if valid_links:
            df = pd.DataFrame(valid_links)
            df = df.sort_values(by="Category Name")
            df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
            print(f"[DONE] Saved to {OUTPUT_CSV}")
            print(f"Sample URL: {valid_links[0]['Leaf URL']}")

    except Exception as e:
        print(f"[ERROR] {e}")

    finally:
        try:
            time.sleep(1)
            driver.quit()
        except:
            pass


if __name__ == "__main__":
    main()