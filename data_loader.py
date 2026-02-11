#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
データローダー: Excelファイルからマスターデータとトランザクションデータを読み込む
"""
import openpyxl
import pandas as pd
from typing import Dict, Tuple, List
from openpyxl.utils import column_index_from_string


def create_master_mapping(file_path: str) -> Tuple[Dict[str, str], Dict[str, str]]:
    """
    マスターデータから記号↔表示名の双方向マッピングを作成

    Args:
        file_path: Excelファイルのパス

    Returns:
        (code_to_name, name_to_code): 記号→表示名、表示名→記号の辞書
    """
    wb = openpyxl.load_workbook(file_path, data_only=True)
    ws = wb['変動要因一覧表']

    code_to_name = {}
    name_to_code = {}

    # BG: 項目名, BH: 記号, BI: 表示名
    col_code = column_index_from_string('BH')
    col_name = column_index_from_string('BI')

    for row_idx in range(4, ws.max_row + 1):
        code_cell = ws.cell(row=row_idx, column=col_code)
        name_cell = ws.cell(row=row_idx, column=col_name)

        code = code_cell.value
        name = name_cell.value

        if code is not None and name is not None:
            code_str = str(code)
            name_str = str(name)
            code_to_name[code_str] = name_str
            name_to_code[name_str] = code_str

    wb.close()

    print(f"マスターデータ読み込み完了: {len(code_to_name)}件")
    return code_to_name, name_to_code


def load_master_data(file_path: str) -> Dict[str, List[Dict[str, str]]]:
    """
    マスターデータを項目名ごとにグループ化して読み込む

    Args:
        file_path: Excelファイルのパス

    Returns:
        項目名をキーとし、{記号, 表示名}のリストを値とする辞書
    """
    wb = openpyxl.load_workbook(file_path, data_only=True)
    ws = wb['変動要因一覧表']

    item_groups = {}

    # BG: 項目名, BH: 記号, BI: 表示名
    col_item = column_index_from_string('BG')
    col_code = column_index_from_string('BH')
    col_name = column_index_from_string('BI')

    for row_idx in range(4, ws.max_row + 1):
        item_cell = ws.cell(row=row_idx, column=col_item)
        code_cell = ws.cell(row=row_idx, column=col_code)
        name_cell = ws.cell(row=row_idx, column=col_name)

        item_name = item_cell.value
        code = code_cell.value
        name = name_cell.value

        if code is not None and name is not None:
            if item_name:
                if item_name not in item_groups:
                    item_groups[item_name] = []
                item_groups[item_name].append({
                    'code': str(code),
                    'name': str(name)
                })

    wb.close()

    print(f"項目グループ数: {len(item_groups)}")
    return item_groups


def load_transaction_data(file_path: str, code_to_name: Dict[str, str]) -> pd.DataFrame:
    """
    構成品リストを読み込み、記号を表示名に変換

    Args:
        file_path: Excelファイルのパス
        code_to_name: 記号→表示名のマッピング辞書

    Returns:
        変換済みのDataFrame
    """
    wb = openpyxl.load_workbook(file_path, data_only=True)
    ws = wb['構成品リスト(通常)-']

    # 列インデックス
    col_d = column_index_from_string('D')   # ロジック名
    col_bl = column_index_from_string('BL')  # 品番
    col_bm = column_index_from_string('BM')  # 加工コード

    # 変動要因列 (BO-BX)
    variant_cols = ['BO', 'BP', 'BQ', 'BR', 'BS', 'BT', 'BU', 'BV', 'BW', 'BX']
    variant_col_indices = {col: column_index_from_string(col) for col in variant_cols}

    # データを読み込み
    data = []
    header_row = 3  # ヘッダーは3行目
    data_start_row = 4

    for row_idx in range(data_start_row, ws.max_row + 1):
        row_data = {
            'row_number': row_idx,  # 元の行番号を保持（保存時に必要）
            'logic_name': ws.cell(row=row_idx, column=col_d).value,
            'part_number': ws.cell(row=row_idx, column=col_bl).value,
            'process_code': ws.cell(row=row_idx, column=col_bm).value,
        }

        # 変動要因列を読み込み、記号→表示名に変換
        for col_name, col_idx in variant_col_indices.items():
            cell_value = ws.cell(row=row_idx, column=col_idx).value

            if cell_value is not None:
                code_str = str(cell_value)
                # 記号を表示名に変換（存在しない場合は元の値を使用）
                display_name = code_to_name.get(code_str, code_str)
                row_data[col_name] = display_name
            else:
                row_data[col_name] = None

        # 空行をスキップ
        if row_data['logic_name'] or row_data['part_number']:
            data.append(row_data)

    wb.close()

    df = pd.DataFrame(data)
    print(f"トランザクションデータ読み込み完了: {len(df)}行")

    return df


def get_variant_column_names() -> List[str]:
    """変動要因列の名前リストを取得"""
    return ['BO', 'BP', 'BQ', 'BR', 'BS', 'BT', 'BU', 'BV', 'BW', 'BX']


if __name__ == "__main__":
    # テスト実行
    file_path = "20260119_HL3.xlsm"

    print("=" * 80)
    print("データローダーのテスト")
    print("=" * 80)

    # マスターマッピングの作成
    code_to_name, name_to_code = create_master_mapping(file_path)
    print(f"\n記号→表示名のサンプル:")
    for i, (code, name) in enumerate(list(code_to_name.items())[:5]):
        print(f"  {code} → {name}")

    # マスターデータの読み込み
    item_groups = load_master_data(file_path)
    print(f"\n項目グループのサンプル:")
    for i, (item_name, items) in enumerate(list(item_groups.items())[:3]):
        print(f"  {item_name}: {len(items)}件")

    # トランザクションデータの読み込み
    df = load_transaction_data(file_path, code_to_name)
    print(f"\nDataFrameの形状: {df.shape}")
    print(f"\n最初の5行:")
    print(df.head())
