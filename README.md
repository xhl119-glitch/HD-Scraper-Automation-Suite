# Home Depot Scraper Suite (HD 采集与查单工具箱)

<!-- 语言切换 / Language Switcher -->
<p align="center">
  <a href="#english">English</a> | <a href="#chinese">中文指南</a>
</p>

---

<div id="english"></div>

## 🇬🇧 English Documentation

### Introduction
This project is a comprehensive automation suite for Home Depot, including category crawling, price-filtered product scraping, detailed data extraction, and order status tracking. It utilizes `undetected-chromedriver` to bypass bot detection mechanisms.

### 📂 File Structure & Workflow

#### Step 1: Category Crawler
*   **File:** `v1_hd_category_crawler.py`
*   **Function:** Crawls the Home Depot Sitemap to extract all "Leaf Categories" (deepest sub-categories).
*   **Output:** Generates `hd_leaf_categories.csv`.

#### Step 2: URL Harvester (Price Filtered)
*   **File:** `v2_hd_url(HD 采集器).py`
*   **Function:** Takes a category URL, scrapes product links across multiple pages, and filters them based on a price range ($10 - $120).
*   **Feature:** Includes logic to match price tags to products accurately.
*   **Output:** Generates a `.txt` file with valid product URLs.

#### Step 3: Data Extractor
*   **File:** `v31_HD(精准采集数据).py`
*   **Function:** detailed scraper. Visits URLs from Step 2 to extract title, price, inventory, delivery dates, and high-res images.
*   **Feature:** Includes "Oops" page detection and auto-restart capability.
*   **Output:** Generates `homedepot_data_{timestamp}.csv`.

#### Step 4: Order Tracker (Bonus)
*   **File:** `v41_hd_order_tracker (hd查单).py`
*   **Function:** Automated order status checking.
*   **Input:** Reads from `orders.txt`.

### 🚀 How to Run
1.  Run **v1** to get categories.
2.  Run **v2**, paste a category URL, and get a list of product links.
3.  Run **v3**, input the list of links, and get the final Excel/CSV data.

---

<div id="chinese"></div>

## 🇨🇳 中文指南 (Chinese Documentation)

### 项目简介
这是一个针对 Home Depot (HD) 的全流程自动化采集套件。项目包含类目爬取、带价格过滤的链接采集、商品详情精准提取以及订单状态查询功能。核心采用了 `undetected-chromedriver` 来绕过网站的反爬虫检测。

### 📂 文件说明与工作流

#### 第一步：类目爬虫
*   **文件名:** `v1_hd_category_crawler.py`
*   **功能:** 访问 HD 网站地图，提取所有最底层的“叶子类目”链接。
*   **输出:** 生成 `hd_leaf_categories.csv` 文件，供第二步使用。

#### 第二步：URL 采集器 (含价格过滤)
*   **文件名:** `v2_hd_url(HD 采集器).py`
*   **功能:** 输入第一步获取的某个类目链接，自动翻页采集商品链接。
*   **特色:** 
    *   内置价格过滤器（默认 $10 - $120）。
    *   智能价格匹配算法，防止价格与商品错位。
*   **输出:** 生成包含商品链接的 `.txt` 文件。

#### 第三步：精准数据提取
*   **文件名:** `v31_HD(精准采集数据).py`
*   **功能:** 读取第二步的链接，逐个进入详情页提取数据。
*   **采集字段:** 标题、价格、库存状态 (In Stock/Store Pickup)、送货日期、高清主图 (1000x1000)。
*   **稳定性:** 包含 "Oops" 页面检测机制，遇到屏蔽会自动重启浏览器继续采集。
*   **输出:** 生成带有时间戳的 `.csv` 表格文件。

#### 第四步：查单工具 (额外功能)
*   **文件名:** `v41_hd_order_tracker (hd查单).py`
*   **功能:** 自动化批量查询订单状态。
*   **输入:** 需要根目录下的 `orders.txt` 文件。

### 🚀 使用步骤
1.  运行 **v1** 脚本，获取所有类目表。
2.  复制一个类目链接，运行 **v2** 脚本，设置页数，获取商品链接列表。
3.  将生成的 txt 文件名（或重命名为 urls.txt）输入给 **v3** 脚本，开始批量采集详情。
4.  最终数据将保存在 CSV 文件中，可直接用 Excel 打开。

### ⚠️ 免责声明
本工具仅供学习与技术研究使用。请勿用于非法用途，请遵守目标网站的 robots.txt 协议。

---
### 📦 Related Tool: Order Tracker (关联工具：自动查单)

**Tired of checking order status manually?**
I have a specialized tool for tracking Home Depot guest orders automatically.
**受够了手动查单？我有专门针对 HD 游客订单的自动化追踪工具。**

👉 **[Go to HD Order Tracker Pro](https://github.com/xhl119-glitch/HD-Order-Tracker-Pro)**

---