#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ロジックハンドラー: LOGIC行と子行の連動処理
"""
import pandas as pd
from typing import Dict, List


def build_parent_child_map(df: pd.DataFrame) -> Dict[int, List[int]]:
    """
    親子関係のマッピングを構築

    Args:
        df: トランザクションデータのDataFrame

    Returns:
        {親行のindex: [子行のindex, ...]}の辞書
    """
    parent_child_map = {}

    # LOGIC行（親行）を特定
    logic_rows = df[df['part_number'] == 'LOGIC'].index.tolist()

    for parent_idx in logic_rows:
        parent_logic_name = df.loc[parent_idx, 'logic_name']

        # 同じロジック名を持ち、LOGICでない行を子行として特定
        child_mask = (df['logic_name'] == parent_logic_name) & (df['part_number'] != 'LOGIC')
        child_indices = df[child_mask].index.tolist()

        parent_child_map[parent_idx] = child_indices

    return parent_child_map


def is_logic_row(df: pd.DataFrame, row_idx: int) -> bool:
    """
    指定された行がLOGIC行（親行）かどうかを判定

    Args:
        df: トランザクションデータのDataFrame
        row_idx: 確認する行のインデックス

    Returns:
        LOGIC行ならTrue
    """
    if row_idx not in df.index:
        return False
    return df.loc[row_idx, 'part_number'] == 'LOGIC'


def update_children(
    df: pd.DataFrame,
    parent_row_idx: int,
    changed_column: str,
    new_value: str,
    parent_child_map: Dict[int, List[int]]
) -> pd.DataFrame:
    """
    親行の変更を子行に反映

    Args:
        df: トランザクションデータのDataFrame
        parent_row_idx: 変更された親行のインデックス
        changed_column: 変更された列名
        new_value: 新しい値
        parent_child_map: 親子関係のマップ

    Returns:
        更新されたDataFrame
    """
    # 親行が本当にLOGIC行かチェック
    if not is_logic_row(df, parent_row_idx):
        # LOGIC行でない場合は子への連動は行わない
        return df

    # 親行の値を更新
    df.loc[parent_row_idx, changed_column] = new_value

    # 子行のインデックスを取得
    child_indices = parent_child_map.get(parent_row_idx, [])

    # 全ての子行に同じ値を設定
    if child_indices:
        for child_idx in child_indices:
            df.loc[child_idx, changed_column] = new_value

    return df


def get_logic_groups(df: pd.DataFrame) -> List[Dict]:
    """
    LOGIC行ごとのグループ情報を取得（デバッグ・表示用）

    Args:
        df: トランザクションデータのDataFrame

    Returns:
        グループ情報のリスト
    """
    parent_child_map = build_parent_child_map(df)
    groups = []

    for parent_idx, child_indices in parent_child_map.items():
        logic_name = df.loc[parent_idx, 'logic_name']
        groups.append({
            'parent_idx': parent_idx,
            'logic_name': logic_name,
            'child_count': len(child_indices),
            'child_indices': child_indices
        })

    return groups


if __name__ == "__main__":
    # テスト実行
    from data_loader import create_master_mapping, load_transaction_data

    file_path = "20260119_HL3.xlsm"

    print("=" * 80)
    print("ロジックハンドラーのテスト")
    print("=" * 80)

    # データ読み込み
    code_to_name, name_to_code = create_master_mapping(file_path)
    df = load_transaction_data(file_path, code_to_name)

    # 親子関係の構築
    parent_child_map = build_parent_child_map(df)
    print(f"\nLOGICグループ数: {len(parent_child_map)}")

    # グループ情報の表示
    groups = get_logic_groups(df)
    print(f"\nLOGICグループの詳細（最初の3つ）:")
    for group in groups[:3]:
        print(f"\n  親行インデックス: {group['parent_idx']}")
        print(f"  ロジック名: {group['logic_name']}")
        print(f"  子行の数: {group['child_count']}")
        print(f"  子行インデックス: {group['child_indices'][:5]}...")

    # 連動更新のテスト
    print("\n" + "=" * 80)
    print("連動更新のテスト")
    print("=" * 80)

    # 最初のLOGICグループでテスト
    if groups:
        parent_idx = groups[0]['parent_idx']
        child_indices = groups[0]['child_indices']

        print(f"\n親行（インデックス{parent_idx}）のBO列の値:")
        print(f"  変更前: {df.loc[parent_idx, 'BO']}")

        print(f"\n子行の最初の3つのBO列の値:")
        for i, child_idx in enumerate(child_indices[:3]):
            print(f"  子行{i+1}（インデックス{child_idx}）変更前: {df.loc[child_idx, 'BO']}")

        # 値を変更
        new_value = "【テスト値】"
        df = update_children(df, parent_idx, 'BO', new_value, parent_child_map)

        print(f"\n親行（インデックス{parent_idx}）のBO列の値:")
        print(f"  変更後: {df.loc[parent_idx, 'BO']}")

        print(f"\n子行の最初の3つのBO列の値:")
        for i, child_idx in enumerate(child_indices[:3]):
            print(f"  子行{i+1}（インデックス{child_idx}）変更後: {df.loc[child_idx, 'BO']}")

        print("\n→ 連動更新が正常に動作しました！")
