"""全國法規資料庫 PCode 查詢；只接受能驗證名稱的官方全文頁。
用法: python get_pcode.py "法規名稱"；無參數使用舊版批次清單。
需要 selenium, webdriver-manager；瀏覽器/driver 安裝須符合機關政策。
"""
import re
import sys
from urllib.parse import urlparse, parse_qs
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

def norm(text):
    return re.sub(r"\s+", "", text or "")

def search_law_pcode(law_name):
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    driver = None
    try:
        driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
        wait = WebDriverWait(driver, 15)
        driver.get("https://law.moj.gov.tw/")
        box = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "input[type='text']")))
        box.clear()
        box.send_keys(law_name, Keys.RETURN)
        wait.until(lambda d: any("pcode=" in (a.get_attribute("href") or "").lower() for a in d.find_elements(By.TAG_NAME, "a")))
        candidates = []
        for link in driver.find_elements(By.TAG_NAME, "a"):
            parsed = urlparse(link.get_attribute("href") or "")
            if parsed.scheme != "https" or parsed.hostname != "law.moj.gov.tw" or not parsed.path.startswith("/LawClass/"):
                continue
            code = parse_qs(parsed.query).get("pcode", [""])[0]
            if re.fullmatch(r"[A-Z]\d+", code) and code not in candidates:
                candidates.append(code)
        for code in candidates:
            url = "https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=" + code
            driver.get(url)
            try:
                wait.until(lambda d: norm(law_name) in norm(d.title))
            except Exception:
                continue
            final = urlparse(driver.current_url)
            if final.hostname == "law.moj.gov.tw" and final.path.lower() == "/lawclass/lawall.aspx" and parse_qs(final.query).get("pcode", [""])[0] == code:
                # Require exact title component, not just substring (e.g. 法 vs 施行細則).
                parts = re.split(r"[-－—|｜]", driver.title)
                if norm(law_name) in [norm(x) for x in parts]:
                    return {"name": law_name, "pcode": code, "url": url}
        return None
    except Exception as exc:
        print("查詢未完成，請用官方網站人工驗證:", exc, file=sys.stderr)
        return None
    finally:
        if driver is not None:
            driver.quit()

def batch_search(names):
    return [r for name in names for r in [search_law_pcode(name)] if r]

if __name__ == "__main__":
    names = [" ".join(sys.argv[1:])] if len(sys.argv) > 1 else [
        "審計法", "促進民間參與公共建設法", "公路法", "汽車運輸業管理規則",
        "身心障礙者權益保障法", "建築技術規則建築設計施工編", "空氣污染防制法",
        "停車場法", "民法", "政府採購法"]
    results = batch_search(names)
    for result in results:
        print(result["name"], result["pcode"], result["url"], sep="\t")
    if len(results) != len(names):
        print("部分法規未驗證，請人工查詢，不得猜測 PCode。", file=sys.stderr)
        sys.exit(1)
