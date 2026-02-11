#!/bin/bash
# Streamlitアプリケーションを起動するスクリプト

echo "========================================"
echo "住宅設備構成品リスト編集ツールを起動中..."
echo "========================================"
echo ""
echo "ブラウザが自動的に開きます。"
echo "開かない場合は、以下のURLにアクセスしてください："
echo "  http://localhost:8501"
echo ""
echo "終了するには、Ctrl+C を押してください。"
echo ""

# Streamlitアプリを起動
streamlit run app.py
