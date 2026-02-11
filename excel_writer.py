#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Excelライター: 編集されたデータをExcelファイルに書き戻す
"""
import openpyxl
import pandas as pd
from typing import Dict
from openpyxl.utils import column_index_from_string
import tempfile
import shutil


def convert_display_to_code(df: pd.DataFrame, name_to_code: Dict[str, str]) -> pd.DataFrame:
    """
    表示名を記号（コード）に逆変換

    Args:
        df: 表示名が入ったDataFrame
        name_to_code: 表示名→記号のマッピング辞書

    Returns:
        記号に変換されたDataFrame（コピー）
    """
    df_copy = df.copy()

    # 変動要因列
    variant_cols = ['BO', 'BP', 'BQ', 'BR', 'BS', 'BT', 'BU', 'BV', 'BW', 'BX']

    for col in variant_cols:
        if col in df_copy.columns:
            # NaNでない値を変換
            df_copy[col] = df_copy[col].apply(
                lambda x: name_to_code.get(str(x), str(x)) if pd.notna(x) else None
            )

    return df_copy


def write_to_excel(
    original_file_path: str,
    df: pd.DataFrame,
    name_to_code: Dict[str, str],
    output_path: str
) -> None:
    """
    編集されたデータをExcelファイルに書き戻す

    Args:
        original_file_path: 元のExcelファイルのパス
        df: 編集されたDataFrame（表示名）
        name_to_code: 表示名→記号のマッピング辞書
        output_path: 出力先のExcelファイルパス
    """
    # 元のExcelファイルをコピー
    shutil.copy2(original_file_path, output_path)

    # コピーしたファイルを開く
    wb = openpyxl.load_workbook(output_path)
    ws = wb['構成品リスト(通常)-']

    # 表示名を記号に変換
    df_codes = convert_display_to_code(df, name_to_code)

    # 変動要因列のインデックス
    variant_cols = ['BO', 'BP', 'BQ', 'BR', 'BS', 'BT', 'BU', 'BV', 'BW', 'BX']
    variant_col_indices = {col: column_index_from_string(col) for col in variant_cols}

    # DataFrameの各行をExcelに書き込み
    for idx, row in df_codes.iterrows():
        excel_row = row['row_number']  # 元のExcelの行番号

        # 変動要因列のみを更新
        for col_name, col_idx in variant_col_indices.items():
            value = row[col_name]

            # Noneの場合は空白に
            if pd.isna(value) or value is None:
                ws.cell(row=excel_row, column=col_idx).value = None
            else:
                ws.cell(row=excel_row, column=col_idx).value = value

    # 保存
    wb.save(output_path)
    wb.close()

    print(f"Excelファイルに書き込み完了: {output_path}")


def create_temp_excel(
    original_file_path: str,
    df: pd.DataFrame,
    name_to_code: Dict[str, str]
) -> str:
    """
    一時的なExcelファイルを作成（ダウンロード用）

    Args:
        original_file_path: 元のExcelファイルのパス
        df: 編集されたDataFrame
        name_to_code: 表示名→記号のマッピング辞書

    Returns:
        一時ファイルのパス
    """
    # 一時ファイルを作成
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.xlsm')
    temp_path = temp_file.name
    temp_file.close()

    # Excelに書き込み
    write_to_excel(original_file_path, df, name_to_code, temp_path)

    return temp_path


if __name__ == "__main__":
    # テスト実行
    from data_loader import create_master_mapping, load_transaction_data

    file_path = "20260119_HL3.xlsm"

    print("=" * 80)
    print("Excelライターのテスト")
    print("=" * 80)

    # データ読み込み
    code_to_name, name_to_code = create_master_mapping(file_path)
    df = load_transaction_data(file_path, code_to_name)

    print(f"\nDataFrameの最初の3行（変換前）:")
    print(df[['logic_name', 'part_number', 'BO', 'BP']].head(3))

    # 表示名→記号への変換テスト
    df_codes = convert_display_to_code(df, name_to_code)

    print(f"\nDataFrameの最初の3行（変換後）:")
    print(df_codes[['logic_name', 'part_number', 'BO', 'BP']].head(3))

    # Excelへの書き込みテスト
    output_path = "test_output.xlsm"
    write_to_excel(file_path, df, name_to_code, output_path)

    print(f"\n→ テスト出力ファイル: {output_path}")

    # 書き込んだファイルを検証
    print("\n検証: 書き込んだファイルを再読み込み...")
    df_verify = load_transaction_data(output_path, code_to_name)
    print(f"再読み込み後のDataFrameの最初の3行:")
    print(df_verify[['logic_name', 'part_number', 'BO', 'BP']].head(3))

    print("\n→ Excel書き込みが正常に動作しました！")
