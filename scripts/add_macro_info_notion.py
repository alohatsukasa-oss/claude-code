#!/usr/bin/env python3
"""
Notion マクロ情報追加スクリプト
直近1ヶ月（2026年2月）の主要マクロ経済指標をNotionページに書き込む

使い方:
    export NOTION_API_KEY="your_notion_integration_token"
    export NOTION_PAGE_ID="your_notion_page_id"
    python3 add_macro_info_notion.py

必要ライブラリ:
    pip install notion-client
"""

import os
import sys
from datetime import datetime

try:
    from notion_client import Client
except ImportError:
    print("Error: notion-client がインストールされていません。")
    print("  pip install notion-client")
    sys.exit(1)


# ============================================================
# 直近1ヶ月（2026年2月）のマクロ経済指標データ
# ============================================================

MACRO_DATA = {
    "period": "2026年2月",
    "us": {
        "label": "🇺🇸 米国",
        "indicators": [
            {
                "name": "GDP成長率（Q4 2025、前期比年率）",
                "value": "+2.2%（速報推計）",
                "note": "Q3 2025の+4.4%から減速。個人消費・設備投資は堅調。",
            },
            {
                "name": "CPI（前年比、2026年1月）",
                "value": "+2.4%",
                "note": "コアCPI +2.5%。前月（+2.7%）から低下傾向継続。2月CPI発表は3/11予定。",
            },
            {
                "name": "非農業部門雇用者数（2月）",
                "value": "▲92,000人",
                "note": "予想（+59,000）を大幅下回る。健康系・製造業・連邦政府で減少。1月分も+126,000に下方修正。",
            },
            {
                "name": "失業率",
                "value": "4.4%",
                "note": "2月も横ばい。平均時給は前月比+0.4%（$37.32、前年比+3.8%）。",
            },
            {
                "name": "FF金利（政策金利）",
                "value": "3.50〜3.75%",
                "note": "2024年9月以降▲175bpの利下げ実施。次回利下げはQ2 2026が想定。年内2回の利下げ予想。",
            },
            {
                "name": "PPI（生産者物価指数）",
                "value": "予想を大幅に上回る",
                "note": "2月末に発表されたPPIがホットな結果となり株式市場が下落。スタグフレーションリスクへの警戒感。",
            },
        ],
    },
    "japan": {
        "label": "🇯🇵 日本",
        "indicators": [
            {
                "name": "GDP成長率（Q4 2025、前期比）",
                "value": "+0.1%",
                "note": "辛うじてプラス成長を維持。FY2025通年は+0.7%予想（日銀）。",
            },
            {
                "name": "CPI（前年比、2026年1月）",
                "value": "+1.5%（総合）",
                "note": "2022年3月以来初めて2%を下回る。コアCPI（生鮮除く）は+2.0%で45ヶ月連続の2%超えに終止符。コアコアは+2.6%。",
            },
            {
                "name": "日銀政策金利",
                "value": "0.75%",
                "note": "インフレ鈍化も追加利上げ方針は変わらず。春闘データ確認後、6月に0.25%利上げ（1.0%）想定。",
            },
            {
                "name": "政治動向",
                "value": "2/8 衆議院選挙",
                "note": "高市早苗首相率いる自民党が316議席の圧勝。「食料品2年間消費税0%」を公約。",
            },
        ],
    },
    "markets": {
        "label": "📊 市場動向（2月月次）",
        "indicators": [
            {
                "name": "S&P 500",
                "value": "▲約1%（月次）",
                "note": "月末終値 6,878.88。AIへの懸念や熱いPPIを嫌気し軟調。ただし均等加重S&Pは年初来+6.4%。",
            },
            {
                "name": "Nasdaq",
                "value": "▲約3%（月次）",
                "note": "昨年3月以来の最悪の月次パフォーマンス。Magnificent 7が年初来▲5%。",
            },
            {
                "name": "ダウ工業株30種",
                "value": "+約0.2%（月次）",
                "note": "2/27終値で▲521ポイント（▲1.05%）。",
            },
            {
                "name": "VIX（恐怖指数）",
                "value": "21.12",
                "note": "20台を回復。市場の不安感が高まっている。",
            },
            {
                "name": "MSCI World（除米）",
                "value": "年初来+約8%",
                "note": "ドル安・バリュエーション割安感から海外株に資金流入。米国株を大幅アウトパフォーム。",
            },
            {
                "name": "リード銘柄・テーマ",
                "value": "Google、ゴールド、バイオテク、エネルギー、素材",
                "note": "ハイベータ株・NVIDIA・Tesla・Meta・Microsoftはアンダーパフォーム。ディフェンシブ・リフレセクターへのシフト。",
            },
        ],
    },
    "outlook": {
        "label": "🔮 今後の注目ポイント",
        "items": [
            "3/11：米国2月CPI発表（インフレ加速 or 鈍化継続が焦点）",
            "4/3：米国3月雇用統計発表",
            "FRBの次回利下げタイミング（Q2 2026が基本シナリオ）",
            "関税政策のインフレ・雇用への波及（スタグフレーションリスク）",
            "日銀の6月利上げ判断（春闘賃上げ率が鍵）",
            "Magnificent 7 vs. 均等加重・海外株のリターン格差の行方",
        ],
    },
}


def build_page_blocks(data: dict) -> list:
    """NotionページのBlocksリストを構築する"""
    blocks = []

    def heading2(text: str) -> dict:
        return {
            "object": "block",
            "type": "heading_2",
            "heading_2": {
                "rich_text": [{"type": "text", "text": {"content": text}}]
            },
        }

    def heading3(text: str) -> dict:
        return {
            "object": "block",
            "type": "heading_3",
            "heading_3": {
                "rich_text": [{"type": "text", "text": {"content": text}}]
            },
        }

    def bullet(text: str) -> dict:
        return {
            "object": "block",
            "type": "bulleted_list_item",
            "bulleted_list_item": {
                "rich_text": [{"type": "text", "text": {"content": text}}]
            },
        }

    def divider() -> dict:
        return {"object": "block", "type": "divider", "divider": {}}

    def callout(text: str, emoji: str = "📌") -> dict:
        return {
            "object": "block",
            "type": "callout",
            "callout": {
                "rich_text": [{"type": "text", "text": {"content": text}}],
                "icon": {"type": "emoji", "emoji": emoji},
                "color": "gray_background",
            },
        }

    # ヘッダー情報
    blocks.append(
        callout(
            f"対象期間：{data['period']}　　作成日：{datetime.now().strftime('%Y-%m-%d')}",
            "📅",
        )
    )
    blocks.append(divider())

    # 米国セクション
    us = data["us"]
    blocks.append(heading2(us["label"]))
    for ind in us["indicators"]:
        blocks.append(heading3(ind["name"]))
        blocks.append(bullet(f"数値：{ind['value']}"))
        if ind.get("note"):
            blocks.append(bullet(f"備考：{ind['note']}"))

    blocks.append(divider())

    # 日本セクション
    jp = data["japan"]
    blocks.append(heading2(jp["label"]))
    for ind in jp["indicators"]:
        blocks.append(heading3(ind["name"]))
        blocks.append(bullet(f"数値：{ind['value']}"))
        if ind.get("note"):
            blocks.append(bullet(f"備考：{ind['note']}"))

    blocks.append(divider())

    # 市場動向セクション
    mkt = data["markets"]
    blocks.append(heading2(mkt["label"]))
    for ind in mkt["indicators"]:
        blocks.append(heading3(ind["name"]))
        blocks.append(bullet(f"数値：{ind['value']}"))
        if ind.get("note"):
            blocks.append(bullet(f"備考：{ind['note']}"))

    blocks.append(divider())

    # 今後の注目ポイント
    outlook = data["outlook"]
    blocks.append(heading2(outlook["label"]))
    for item in outlook["items"]:
        blocks.append(bullet(item))

    blocks.append(divider())

    # データソース
    blocks.append(heading2("📚 主な参照ソース"))
    sources = [
        "BLS (Bureau of Labor Statistics) — CPI, 雇用統計",
        "BEA (Bureau of Economic Analysis) — GDP",
        "Federal Reserve / St. Louis Fed — 政策金利",
        "日本銀行 (BOJ) — 政策金利・物価見通し",
        "総務省統計局 — 日本CPI",
        "CNBC, UPI, Goldman Sachs, Deloitte, Bespoke Investment Group — 市場・見通し",
    ]
    for s in sources:
        blocks.append(bullet(s))

    return blocks


def create_macro_page(notion: Client, parent_page_id: str) -> str:
    """Notionに新しいマクロ情報ページを作成する"""
    title = f"マクロ情報メモ — {MACRO_DATA['period']}"

    page = notion.pages.create(
        parent={"type": "page_id", "page_id": parent_page_id},
        properties={
            "title": {
                "title": [{"type": "text", "text": {"content": title}}]
            }
        },
        children=build_page_blocks(MACRO_DATA),
    )

    return page["id"], page["url"]


def main():
    api_key = os.environ.get("NOTION_API_KEY")
    page_id = os.environ.get("NOTION_PAGE_ID")

    if not api_key:
        print("Error: 環境変数 NOTION_API_KEY が設定されていません。")
        print("  export NOTION_API_KEY='your_integration_token'")
        sys.exit(1)

    if not page_id:
        print("Error: 環境変数 NOTION_PAGE_ID が設定されていません。")
        print("  export NOTION_PAGE_ID='your_parent_page_id'")
        sys.exit(1)

    notion = Client(auth=api_key)

    print(f"Notionに {MACRO_DATA['period']} のマクロ情報を書き込んでいます...")

    page_id_created, url = create_macro_page(notion, page_id)

    print(f"✅ ページ作成完了！")
    print(f"   ページID : {page_id_created}")
    print(f"   URL      : {url}")


if __name__ == "__main__":
    main()
