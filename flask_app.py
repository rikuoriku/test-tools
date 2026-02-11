#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Flask Backend API for 構成品リスト編集
"""
from flask import Flask, render_template, jsonify, request, send_file
from flask_cors import CORS
from data_loader import create_master_mapping, load_transaction_data, get_variant_column_names
from logic_handler import build_parent_child_map, update_children
from excel_writer import create_temp_excel
import pandas as pd
import os

app = Flask(__name__)
CORS(app)

# グローバル変数でデータを保持
data_store = {
    'df': None,
    'code_to_name': None,
    'name_to_code': None,
    'parent_child_map': None,
    'original_file': '20260119_HL3.xlsm'
}


@app.route('/')
def index():
    """メインページを表示"""
    return render_template('index.html')


@app.route('/api/load', methods=['POST'])
def load_data():
    """Excelファイルを読み込み"""
    try:
        file_path = data_store['original_file']

        # マスターデータの読み込み
        code_to_name, name_to_code = create_master_mapping(file_path)
        data_store['code_to_name'] = code_to_name
        data_store['name_to_code'] = name_to_code

        # トランザクションデータの読み込み
        df = load_transaction_data(file_path, code_to_name)
        data_store['df'] = df

        # 親子関係マップの構築
        parent_child_map = build_parent_child_map(df)
        data_store['parent_child_map'] = parent_child_map

        return jsonify({
            'success': True,
            'message': f'データを読み込みました: {len(df)}行',
            'row_count': len(df),
            'logic_group_count': len(parent_child_map)
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/data', methods=['GET'])
def get_data():
    """データを取得"""
    if data_store['df'] is None:
        return jsonify({'success': False, 'error': 'データが読み込まれていません'}), 400

    df = data_store['df']

    # DataFrameをJSON形式に変換
    data = df.to_dict('records')

    return jsonify({
        'success': True,
        'data': data,
        'columns': list(df.columns)
    })


@app.route('/api/master', methods=['GET'])
def get_master():
    """マスターデータを取得（プルダウン用）"""
    if data_store['code_to_name'] is None:
        return jsonify({'success': False, 'error': 'マスターデータが読み込まれていません'}), 400

    # 全ての表示名をソートして返す
    display_names = sorted(list(set(data_store['code_to_name'].values())))

    return jsonify({
        'success': True,
        'display_names': display_names
    })


@app.route('/api/update', methods=['POST'])
def update_cell():
    """セルを更新（LOGIC連動含む）"""
    try:
        req_data = request.json
        row_idx = req_data['row_index']
        column = req_data['column']
        new_value = req_data['new_value']

        df = data_store['df']
        parent_child_map = data_store['parent_child_map']

        # セルの値を更新
        df.loc[row_idx, column] = new_value

        # LOGIC行の場合、子行も更新
        if df.loc[row_idx, 'part_number'] == 'LOGIC':
            df = update_children(df, row_idx, column, new_value, parent_child_map)
            data_store['df'] = df

            # 更新された子行のインデックスを返す
            child_indices = parent_child_map.get(row_idx, [])

            return jsonify({
                'success': True,
                'is_logic': True,
                'child_indices': child_indices,
                'message': f'{len(child_indices)}件の子行を更新しました'
            })

        return jsonify({'success': True, 'is_logic': False})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/download', methods=['GET'])
def download_excel():
    """編集済みExcelファイルをダウンロード"""
    try:
        df = data_store['df']
        name_to_code = data_store['name_to_code']
        original_file = data_store['original_file']

        if df is None:
            return jsonify({'success': False, 'error': 'データがありません'}), 400

        # 一時ファイルを作成
        temp_path = create_temp_excel(original_file, df, name_to_code)

        return send_file(
            temp_path,
            as_attachment=True,
            download_name='構成品リスト_編集済み.xlsm',
            mimetype='application/vnd.ms-excel.sheet.macroEnabled.12'
        )

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


if __name__ == '__main__':
    print("=" * 80)
    print("構成品リスト編集ツール (Flask版)")
    print("=" * 80)
    print("\nアクセス: http://localhost:5001")
    print("終了: Ctrl+C\n")

    app.run(debug=True, host='0.0.0.0', port=5001)
