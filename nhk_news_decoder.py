# -*- coding: utf-8 -*-
import feedparser
import requests
from datetime import datetime
import time
import webbrowser
import os
import sys
# WikipediaとJanomeライブラリをインポート
import wikipedia
from janome.tokenizer import Tokenizer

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
        # Wikipediaの言語設定を日本語に設定
        wikipedia.set_lang("ja")
        # Janomeのトークナイザーを初期化
        self.t = Tokenizer()
    
    def fetch_news(self, category='主要', max_items=10):
        """
        指定カテゴリのニュースを取得
        """
        try:
            url = self.rss_urls.get(category, self.rss_urls['主要'])
            print(f"📰 {category}ニュースを取得中...")
            
            feed = feedparser.parse(url, request_headers={'user-agent': 'NHK-News-Decoder-Client'})
            
            if feed.bozo:
                if hasattr(feed.bozo_exception, 'getMessage'):
                    error_detail = feed.bozo_exception.getMessage()
                else:
                    error_detail = str(feed.bozo_exception)
                print(f"⚠️ フィードの解析で問題が発生しました ({category}): {error_detail}")
                return []
            
            news_items = []
            for i, entry in enumerate(feed.entries[:max_items]):
                published_date = entry.get('published', '')
                try:
                    if entry.get('published_parsed'):
                        dt = datetime(*entry.published_parsed[:6])
                        published_date = dt.strftime('%Y-%m-%d %H:%M')
                except Exception:
                    pass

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
            
    def extract_keywords(self, text):
        """
        Janomeを使ってテキストから名詞（キーワード）を抽出し、検索キーワードを生成する
        """
        keywords = []
        # トークン（単語）に分割
        for token in self.t.tokenize(text):
            # 品詞の先頭が「名詞」であるものを抽出
            if token.part_of_speech.startswith('名詞'):
                # 助数詞や日付、記号など、検索のノイズになる単語を除外（適宜調整可能）
                if '名詞,数' in token.part_of_speech or '名詞,代名詞' in token.part_of_speech or '名詞,非自立' in token.part_of_speech:
                    continue
                keywords.append(token.surface)
        
        # 抽出された名詞を結合して、検索キーワードとする
        # 例: 「イラン大統領」「制裁解除」-> "イラン大統領 制裁解除"
        # 検索キーワードの長さを最大3つ程度の単語に制限することで、精度を向上させる
        return " ".join(keywords[:4])


    def search_wikipedia(self, title):
        """
        ニュースタイトルからキーワードを抽出し、Wikipediaを検索して要約とURLを表示
        """
        # ニュースタイトルからキーワードを抽出
        keyword = self.extract_keywords(title)
        
        if not keyword:
            print(f"💡 ニュースタイトルから有効な検索キーワードを抽出できませんでした。")
            print(f"元のタイトル: {title}")
            return
            
        print(f"\n🔍 Wikipediaで「{keyword}」を検索中...")
        print(f"(元タイトル: {title[:30]}...)") # 元タイトルも表示

        try:
            # 検索結果の候補を取得
            # 抽出したキーワードで検索
            search_results = wikipedia.search(keyword, results=1)
            
            if not search_results:
                print(f"💡 Wikipediaに「{keyword}」に関連する記事は見つかりませんでした。")
                return

            # 最も関連性の高い記事のタイトルを取得
            page_title = search_results[0]
            
            # 記事ページを取得
            page = wikipedia.page(page_title, auto_suggest=False)
            
            print(f"\n[📖 Wikipedia記事: {page.title}]")
            summary = page.summary
            
            # 長すぎる要約を短縮して表示
            display_summary = summary
            if len(summary) > 500:
                display_summary = summary[:500] + "..."
            
            print(display_summary)
            print(f"\n🔗 記事のURL: {page.url}")
            print("-" * 60)
            
        except wikipedia.exceptions.PageError:
            print(f"💡 Wikipediaに「{keyword}」という正確なタイトルの記事はありません。")
        except wikipedia.exceptions.DisambiguationError as e:
            print(f"💡 曖昧さ回避ページが見つかりました。「{keyword}」は複数の意味を持つ可能性があります。")
            print(f"候補: {', '.join(e.options[:5])}...")
            print(f"より具体的なキーワードで再検索してください。")
        except Exception as e:
            print(f"❌ Wikipedia検索エラー: {e}")

    def display_news_interactive(self, news_items, show_summary=False):
        """
        ニュースを見やすく表示し、URLアクセスおよびWikipedia検索機能付き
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
                print(f"    📅 {item['published']}")

            if show_summary and item['summary']:
                summary = item['summary']
                if len(summary) > 100:
                    summary = summary[:100].strip() + "..."
                print(f"    💭 {summary}")

            print(f"    🔗 {item['link']}")
        
        print(f"\n{'='*60}")
        print("記事番号を入力するとブラウザで開きます")
        print("💡 **W + 記事番号** (例: W5) で、記事タイトルをWikipediaで検索できます")
        print("保存: 's' を入力")
        print("戻る: Enter または 'q' を入力")
        print("="*60)
        
        while True:
            choice = input("\n選択してください (記事番号/W + 番号/s/Enter): ").strip()
            
            if choice == '' or choice.lower() == 'q':
                break
            elif choice.lower() == 's':
                self.save_to_file(news_items)
            elif choice.lower().startswith('w'):
                # W + 番号 の処理
                try:
                    article_num = int(choice[1:])
                    if 1 <= article_num <= len(news_items):
                        title_to_search = news_items[article_num - 1]['title']
                        # ニュースタイトルではなく、抽出したキーワードで検索
                        self.search_wikipedia(title_to_search) 
                    else:
                        print(f"❌ 1から{len(news_items)}の番号を入力してください")
                except ValueError:
                    print("❌ 'W'の後に記事番号を入力してください (例: W3)")
                except IndexError:
                    print("❌ 'W'の後に記事番号を入力してください")
            else:
                # 記事番号の処理（ブラウザで開く）
                try:
                    article_num = int(choice)
                    if 1 <= article_num <= len(news_items):
                        url = news_items[article_num - 1]['link']
                        title = news_items[article_num - 1]['title']
                        print(f"🌐 ブラウザで開いています: {title}")
                        webbrowser.open(url)
                    else:
                        print(f"❌ 1から{len(news_items)}の番号を入力してください")
                except ValueError:
                    print("❌ 数字、'W+番号'、's'、またはEnterを入力してください")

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
                f.write(f"【ニュース取得記録】\n")
                f.write(f"ソース: NHKニュース RSSフィード\n")
                f.write(f"実行日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 60 + "\n\n")
                
                if isinstance(news_data, dict):
                    for category, items in news_data.items():
                        f.write(f"▼▼▼ カテゴリ: {category} ▼▼▼\n")
                        for i, item in enumerate(items, 1):
                            f.write(f"{i:2d}. {item['title']}\n")
                            if item['published']:
                                f.write(f"    公開日時: {item['published']}\n")
                            f.write(f"    URL: {item['link']}\n")
                            if item['summary']:
                                f.write(f"    概要: {item['summary']}\n")
                        f.write("-" * 30 + "\n\n")
                else:
                    category_name = news_data[0]['category'] if news_data else "ニュース"
                    f.write(f"【{category_name}】\n")
                    for i, item in enumerate(news_data, 1):
                        f.write(f"{i:2d}. {item['title']}\n")
                        if item['published']:
                            f.write(f"    公開日時: {item['published']}\n")
                        f.write(f"    URL: {item['link']}\n")
                        if item['summary']:
                            f.write(f"    概要: {item['summary']}\n")
            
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
    
    print("=" * 40)
    
    while True:
        print("\n📋 メニュー:")
        print("1. 主要ニュース")
        print("2. 特定カテゴリ")
        print("3. 全カテゴリ")
        print("4. 終了")
        
        choice = input("\nオプションを選択してください (1-4): ").strip()
        
        if choice == '1':
            news = fetcher.fetch_news('主要', 15)
            fetcher.display_news_interactive(news, show_summary=True)
        
        elif choice == '2':
            print("\n📂 カテゴリ選択:")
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
                    news = fetcher.fetch_news(selected_cat, max_items)
                    fetcher.display_news_interactive(news, show_summary=True)
                else:
                    print("❌ 無効なセグメント番号です")
            except ValueError:
                print("❌ 数字または 'q' を入力してください")
        
        elif choice == '3':
            max_per_cat = int(input("カテゴリごとの取得件数 (デフォルト3): ") or "3")
            all_news = fetcher.fetch_all_categories(max_per_cat)
            
            for category, items in all_news.items():
                print(f"\n======== 📂 {category} ========")
                for i, item in enumerate(items, 1):
                    summary = item['summary'][:50].strip() + "..." if item['summary'] else ""
                    print(f"{i:2d}. {item['title']} ({item['published'].split(' ')[0] if item['published'] else '日付不明'}) {summary}")
                print("-" * 50)
            
            save = input("\n全てのデコード結果をファイルに保存しますか？ (y/n): ").strip().lower()
            if save == 'y':
                fetcher.save_to_file(all_news)
        
        elif choice == '4':
            print("👋 終了します。")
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
        sys.exit(1)
    
    try:
        import requests
    except ImportError:
        print("❌ requestsライブラリがインストールされていません")
        print("以下のコマンドでインストールしてください:")
        print("pip install requests")
        sys.exit(1)
        
    try:
        import wikipedia
    except ImportError:
        print("❌ wikipediaライブラリがインストールされていません")
        print("以下のコマンドでインストールしてください:")
        print("pip install wikipedia")
        sys.exit(1)

    # Janomeライブラリの確認（新規追加）
    try:
        from janome.tokenizer import Tokenizer
    except ImportError:
        print("❌ Janomeライブラリがインストールされていません")
        print("以下のコマンドでインストールしてください:")
        print("pip install Janome")
        sys.exit(1)

    # メインプロジェクトの実行
    information_decode_session()
