#!/usr/bin/env python3
"""
Instagram Follower URL Scraper - Based on Qiita Article
指定したアカウントの各フォロワーのURLを取得するスクリプト
参考: https://qiita.com/hikusema189/items/b183d347ec1746a782c6
"""

import time
import random
import sys
import json
from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager

# 設定（ここで変更可能）
TARGET_ACCOUNT = "watanabenaomi703"  # 対象アカウントID
MAX_FOLLOWERS = 20            # 取得するフォロワー数
SCROLL_COUNT = 30             # スクロール回数（200回で約2300人取得可能）
DELAY_SECONDS = 10            # リクエスト間隔（秒）
SHOW_BROWSER = False          # ブラウザを表示するか（デバッグ用）

# ログイン情報（必要に応じて設定）
USERNAME = "****"  # Instagramユーザー名
PASSWORD = "****"  # Instagramパスワード

def setup_driver():
    """Chromeドライバーの設定"""
    chrome_options = Options()
    
    if not SHOW_BROWSER:
        chrome_options.add_argument("--headless")
    
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    # User-Agentを設定
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    
    # JavaScriptでwebdriverプロパティを削除
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    return driver

def wait_for_element(driver, by, value, timeout=10):
    """要素の読み込みを待機"""
    try:
        element = WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((by, value))
        )
        return element
    except TimeoutException:
        return None

def login_to_instagram(driver):
    """Instagramにログイン"""
    if not USERNAME or not PASSWORD:
        print("ログイン情報が設定されていません")
        print("USERNAMEとPASSWORDを設定してください")
        return False
    
    try:
        print("Instagramにログイン中...")
        driver.get('https://www.instagram.com/accounts/login/?source=auth_switcher')
        time.sleep(2)
        
        # ユーザー名入力
        username_field = driver.find_element(By.NAME, "username")
        username_field.send_keys(USERNAME)
        print("ユーザー名を入力しました")
        
        # パスワード入力
        password_field = driver.find_element(By.NAME, "password")
        password_field.send_keys(PASSWORD)
        password_field.send_keys(Keys.RETURN)
        print("パスワードを入力してログインしました")
        time.sleep(10)
        
        # ログイン成功を確認
        if "instagram.com" in driver.current_url and "login" not in driver.current_url:
            print("ログインに成功しました")
            return True
        else:
            print("ログインに失敗しました")
            return False
            
    except Exception as e:
        print(f"ログインエラー: {e}")
        return False

def get_follower_urls():
    """フォロワーのURLを取得"""
    print(f"フォロワーURL取得開始: {TARGET_ACCOUNT}")
    
    driver = setup_driver()
    follower_urls = []
    
    try:
        # ログイン
        if not login_to_instagram(driver):
            print("ログインに失敗したため、処理を終了します")
            return follower_urls
        
        # 対象アカウントページにアクセス
        print(f"対象アカウントページにアクセス中: {TARGET_ACCOUNT}")
        driver.get(f'https://www.instagram.com/{TARGET_ACCOUNT}/')
        time.sleep(3)
        
        print(f"ページタイトル: {driver.title}")
        
        # フォロワーボタンを探す（複数のセレクタを試す）
        follower_selectors = [
            "li.Y8-fY:nth-child(2)",  # 元の記事のセレクタ
            "a[href*='/followers/']",
            "//a[contains(@href, '/followers/')]",
            "//span[contains(text(), 'followers')]/parent::a"
        ]
        
        follower_button = None
        for selector in follower_selectors:
            try:
                if selector.startswith("//"):
                    # XPathの場合
                    follower_button = driver.find_element(By.XPATH, selector)
                else:
                    # CSSセレクタの場合
                    follower_button = driver.find_element(By.CSS_SELECTOR, selector)
                print(f"フォロワーボタン発見: {selector}")
                break
            except NoSuchElementException:
                continue
        
        if not follower_button:
            print("フォロワーボタンが見つかりません")
            print("利用可能なリンク:")
            links = driver.find_elements(By.TAG_NAME, "a")
            for link in links[:10]:
                try:
                    href = link.get_attribute("href")
                    text = link.text
                    if href and "instagram.com" in href:
                        print(f"  {text}: {href}")
                except:
                    continue
            return follower_urls
        
        # フォロワーボタンをクリック
        print("フォロワーボタンをクリック中...")
        follower_button.click()
        time.sleep(3)
        
        # ポップアップウィンドウ（ダイアログ）を探す
        dialog_selectors = [
            "div.isgrP",  # 元の記事のセレクタ
            "div[role='dialog']",
            "//div[@role='dialog']"
        ]
        
        dialog = None
        for selector in dialog_selectors:
            try:
                if selector.startswith("//"):
                    dialog = driver.find_element(By.XPATH, selector)
                else:
                    dialog = driver.find_element(By.CSS_SELECTOR, selector)
                print(f"ダイアログ発見: {selector}")
                break
            except NoSuchElementException:
                continue
        
        if not dialog:
            print("フォロワーダイアログが見つかりません")
            return follower_urls
        
        # ポップアップウィンドウをスクロールしてフォロワーを読み込み
        print(f"フォロワー読み込み中... (スクロール回数: {SCROLL_COUNT})")
        for i in range(SCROLL_COUNT):
            driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", dialog)
            # ランダムな遅延（0.5-1.0秒）
            time.sleep(random.randint(500, 1000) / 1000)
            
            if (i + 1) % 5 == 0:
                print(f"スクロール進捗: {i + 1}/{SCROLL_COUNT}")
        
        # フォロワー要素を直接取得（Seleniumを使用）
        print("フォロワーURLを抽出中...")
        
        # フォロワー要素を探す（複数のセレクタを試す）
        follower_element_selectors = [
            "//div[@role='dialog']//a[@role='link']",
            "//div[@role='dialog']//a[contains(@href, '/')]",
            "//div[contains(@class, 'modal')]//a",
            "//div[@role='dialog']//div[@data-testid='cellInnerDiv']//a"
        ]
        
        follower_elements = []
        for selector in follower_element_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                if elements:
                    follower_elements = elements
                    print(f"フォロワー要素発見: {selector} ({len(elements)}件)")
                    break
            except:
                continue
        
        # フォロワーのURLを抽出
        for element in follower_elements[:MAX_FOLLOWERS]:
            try:
                href = element.get_attribute("href")
                if href and "/" in href:
                    username = href.split("/")[-2]
                    if username and username != TARGET_ACCOUNT:
                        profile_url = f"https://www.instagram.com/{username}/"
                        follower_urls.append({
                            "username": username,
                            "profile_url": profile_url
                        })
                        print(f"フォロワーURL追加: {username} -> {profile_url}")
            except Exception as e:
                print(f"要素処理エラー: {e}")
                continue
                
    except Exception as e:
        print(f"エラー: {e}")
    
    finally:
        driver.quit()
        print("ブラウザを終了しました")
    
    return follower_urls

def save_to_json(follower_urls, username):
    """フォロワーURLをJSONファイルに保存"""
    if not follower_urls:
        print("保存するフォロワーURLがありません")
        return
    
    filename = f"follower_urls_of_{username}.json"
    
    # JSONデータを作成
    json_data = {
        "target_account": username,
        "total_followers": len(follower_urls),
        "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "followers": follower_urls
    }
    
    # JSONファイルに保存
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(json_data, f, ensure_ascii=False, indent=2)
    
    print(f"JSONファイルを作成しました: {filename}")
    print(f"保存件数: {len(follower_urls)}件")

def main():
    """メイン実行"""
    print("=== Instagram Follower URL Scraper ===")
    print(f"対象アカウント: {TARGET_ACCOUNT}")
    print(f"取得件数: {MAX_FOLLOWERS}件")
    print(f"スクロール回数: {SCROLL_COUNT}回")
    print(f"間隔: {DELAY_SECONDS}秒")
    print(f"ブラウザ表示: {SHOW_BROWSER}")
    print()
    
    # フォロワーURL取得
    follower_urls = get_follower_urls()
    
    # 結果表示
    print(f"\n=== 取得結果 ===")
    print(f"取得完了: {len(follower_urls)}件")
    print()
    
    if follower_urls:
        print("フォロワーURL一覧:")
        for i, follower in enumerate(follower_urls, 1):
            print(f"{i}. {follower['username']}")
            print(f"   URL: {follower['profile_url']}")
            print()
        
        # JSONファイルに保存
        save_to_json(follower_urls, TARGET_ACCOUNT)
        
        # URLのみのリストも表示
        print("=== URLのみのリスト ===")
        for follower in follower_urls:
            print(follower['profile_url'])
    else:
        print("フォロワーURLを取得できませんでした")
        print("\n考えられる原因:")
        print("- アカウントが存在しない")
        print("- アカウントがプライベート")
        print("- Instagramのページ構造が変更された")
        print("- ログインが必要（USERNAMEとPASSWORDを設定してください）")

if __name__ == "__main__":
    main() 