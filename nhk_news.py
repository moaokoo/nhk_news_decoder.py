import feedparser
import requests
from datetime import datetime
import time
import webbrowser
import os
import sys # sysモジュールを追加

class NHKNewsFetcher:
    def __init__(self):
        # NHKのRSSフィードURL
        self.rss_urls = {
            '主要': 'https://www3.nhk.or.jp/rss/news/cat0.xml',
            '社会': 'https://www3.nhk.or.jp/rss/news/cat1.xml',
            '文化・エンタメ': 'https://www3.nhk.or.jp/rss/news/cat2.xml',
            '科学・医療': 'https://www3.nhk.or.jp/rss/news/cat3.xml',
            '政治': 'https://www3.nhk.or.jp/rss/news/cat4.xml',
            '経済': 'https://www3.nhk.or.jp/rss/news/cat5.xml',
            '国際': 'https://www3.nhk.or.jp/rss/news/cat6.xml',
            'スポーツ': 'https://www3.nhk.or.jp/rss/news/cat7.xml'
        }
    
    def fetch_news(self, category='主要', max_items=10):
        """
        指定カテゴリのニュースを取得
        """
        try:
            url = self.rss_urls.get(category, self.rss_urls['主要'])
            print(f"📰 {category}ニュースを取得中...")
            
            # RSSフィードを取得
            # タイムアウトを設定して、ネットワークの問題に対応
            feed = feedparser.parse(url, request_headers={'user-agent': 'NHK-News-Decoder-Client'})
            
            if feed.bozo:
                # feedparserのエラー詳細を表示
                if hasattr(feed.bozo_exception, 'getMessage'):
                     error_detail = feed.bozo_exception.getMessage()
                else:
                     error_detail = str(feed.bozo_exception)
                print(f"⚠️ フィードの解析で問題が発生しました ({category}): {error_detail}")
                return []
            
            news_items = []
            for i, entry in enumerate(feed.entries[:max_items]):
                # 日付のフォーマットが異なる場合に備えて、publishedを適切に処理
                published_date = entry.get('published', '')
                try:
                    # published_parsedが存在すればそれを優先
                    if entry.get('published_parsed'):
                         dt = datetime(*entry.published_parsed[:6])
                         published_date = dt.strftime('%Y-%m-%d %H:%M')
                except Exception:
                     pass # 変換失敗時はそのままの文字列を使用

                # summaryのHTMLタグ除去はrequestsをインポートしているが使わないため、
                # ここでは簡単な置換のみ行う
                summary_text = entry.get('summary', '')
                summary_cleaned = summary_text.replace('<br />', ' ').replace('<p>', '').replace('</p>', '').strip()
                
                news_item = {
                    'title': entry.title,
                    'link': entry.link,
                    'published': published_date,
                    'summary': summary_cleaned,
                    'category': category
                }
                news_items.append(news_item)
            
            return news_items
            
        except Exception as e:
            print(f"❌ エラーが発生しました ({category}): {e}")
            return []
    
    def display_news_interactive(self, news_items, show_summary=False):
        """
        ニュースを見やすく表示し、URLアクセス機能付き
        """
        if not news_items:
            print("📭 ニュースが見つかりませんでした")
            return
        
        print(f"\n{'='*60}")
        print(f"📺 NHKニュース - {news_items[0]['category']} ({len(news_items)}件)")
        print(f"🕐 取得時刻: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*60}")
        
        for i, item in enumerate(news_items, 1):
            print(f"\n{i:2d}. {item['title']}")
            
            if item['published']:
                print(f"    📅 {item['published']}")

            if show_summary and item['summary']:
                summary = item['summary']
                if len(summary) > 100:
                    summary = summary[:100].strip() + "..."
                print(f"    💭 {summary}")

            print(f"    🔗 {item['link']}")
        
        print(f"\n{'='*60}")
        print("記事番号を入力するとブラウザで開きます")
        print("保存: 's' を入力")
        print("戻る: Enter または 'q' を入力")
        print("="*60)
        
        while True:
            choice = input("\n選択してください (記事番号/s/Enter): ").strip().lower()
            
            if choice == '' or choice == 'q':
                break
            elif choice == 's':
                self.save_to_file(news_items)
                # save_to_file内で保存メッセージが出力されるため、ここでは不要
            else:
                try:
                    article_num = int(choice)
                    if 1 <= article_num <= len(news_items):
                        url = news_items[article_num - 1]['link']
                        title = news_items[article_num - 1]['title']
                        print(f"🌐 ブラウザで開いています: {title}")
                        # webbrowserは環境によっては動作しない可能性があります
                        webbrowser.open(url)
                    else:
                        print(f"❌ 1から{len(news_items)}の番号を入力してください")
                except ValueError:
                    print("❌ 数字、's'、またはEnterを入力してください")
    
    def fetch_all_categories(self, max_per_category=5):
        """
        全カテゴリからニュースを取得
        """
        print("🌐 全カテゴリのニュースを取得しています...")
        all_news = {}
        
        for category in self.rss_urls.keys():
            news = self.fetch_news(category, max_per_category)
            if news:
                all_news[category] = news
            # サーバーに負荷をかけないよう少し待機（元のコードから変更なし）
            time.sleep(0.5)
        
        return all_news
    
    def save_to_file(self, news_data, filename=None):
        """
        ニュースをファイルに保存
        """
        if filename is None:
            filename = f"nhk_news_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(f"【ニュース取得記録】\n") # シンプル化
                f.write(f"ソース: NHKニュース RSSフィード\n")
                f.write(f"実行日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 60 + "\n\n")
                
                if isinstance(news_data, dict):
                    # 全カテゴリの場合
                    for category, items in news_data.items():
                        f.write(f"▼▼▼ カテゴリ: {category} ▼▼▼\n")
                        for i, item in enumerate(items, 1):
                            f.write(f"{i:2d}. {item['title']}\n")
                            if item['published']:
                                f.write(f"    公開日時: {item['published']}\n")
                            f.write(f"    URL: {item['link']}\n")
                            if item['summary']:
                                f.write(f"    概要: {item['summary']}\n")
                        f.write("-" * 30 + "\n\n")
                else:
                    # 単一カテゴリの場合
                    category_name = news_data[0]['category'] if news_data else "ニュース"
                    f.write(f"【{category_name}】\n")
                    for i, item in enumerate(news_data, 1):
                        f.write(f"{i:2d}. {item['title']}\n")
                        if item['published']:
                            f.write(f"    公開日時: {item['published']}\n")
                        f.write(f"    URL: {item['link']}\n")
                        if item['summary']:
                                f.write(f"    概要: {item['summary']}\n")
            
            print(f"💾 ニュースを {filename} に保存しました")
            return filename
            
        except Exception as e:
            print(f"❌ ファイル保存エラー: {e}")
            return None


def information_decode_session():
    """
    【インフォメーション・デコード・セッション】を実行するメイン関数
    """
    fetcher = NHKNewsFetcher()
    
    # print("📰 プロジェクト名: インフォメーション・デコード・セッション") # 削除
    print("=" * 40)
    
    while True:
        print("\n📋 メニュー:") # シンプル化
        print("1. 主要ニュース") # シンプル化
        print("2. 特定カテゴリ") # シンプル化
        print("3. 全カテゴリ") # シンプル化
        print("4. 終了") # シンプル化
        
        choice = input("\nオプションを選択してください (1-4): ").strip() # プロンプトをシンプル化
        
        if choice == '1':
            # 主要ニュース (対話型)
            news = fetcher.fetch_news('主要', 15)
            fetcher.display_news_interactive(news)
        
        elif choice == '2':
            # カテゴリ選択
            print("\n📂 カテゴリ選択:") # シンプル化
            categories = list(fetcher.rss_urls.keys())
            for i, cat in enumerate(categories, 1):
                print(f"{i:2d}. {cat}")
            
            try:
                cat_choice_input = input("カテゴリ番号を選択 (qで戻る): ").strip()
                if cat_choice_input.lower() == 'q':
                    continue
                    
                cat_choice = int(cat_choice_input) - 1
                
                if 0 <= cat_choice < len(categories):
                    selected_cat = categories[cat_choice]
                    max_items = int(input("取得件数 (デフォルト10): ") or "10")
                    # show_summary=Trueで詳細表示
                    news = fetcher.fetch_news(selected_cat, max_items)
                    fetcher.display_news_interactive(news, show_summary=True)
                else:
                    print("❌ 無効なセグメント番号です")
            except ValueError:
                print("❌ 数字または 'q' を入力してください")
        
        elif choice == '3':
            # 全カテゴリ
            max_per_cat = int(input("カテゴリごとの取得件数 (デフォルト3): ") or "3")
            all_news = fetcher.fetch_all_categories(max_per_cat)
            
            # 全てのカテゴリを一度に表示
            for category, items in all_news.items():
                print(f"\n======== 📂 {category} ========")
                # 全カテゴリ表示ではインタラクティブをスキップし、一覧表示に留める
                for i, item in enumerate(items, 1):
                     summary = item['summary'][:50].strip() + "..." if item['summary'] else ""
                     print(f"{i:2d}. {item['title']} ({item['published'].split(' ')[0] if item['published'] else '日付不明'}) {summary}")
                print("-" * 50)
            
            # 全体保存のオプション
            save = input("\n全てのデコード結果をファイルに保存しますか？ (y/n): ").strip().lower()
            if save == 'y':
                fetcher.save_to_file(all_news)
        
        elif choice == '4':
            print("👋 終了します。") # シンプル化
            break
            
        else:
            print("❌ 1-4のオプションを選択してください")


if __name__ == "__main__":
    # 必要なライブラリのインストール確認
    try:
        import feedparser
    except ImportError:
        print("❌ feedparserライブラリがインストールされていません")
        print("以下のコマンドでインストールしてください:")
        print("pip install feedparser")
        # 実行環境がローカルでない場合はインストールができないため、終了
        sys.exit(1)
    
    # requestsも使われているため、念のため確認
    try:
        import requests
    except ImportError:
        print("❌ requestsライブラリがインストールされていません")
        print("以下のコマンドでインストールしてください:")
        print("pip install requests")
        sys.exit(1)

    # メインプロジェクトの実行
    information_decode_session()
