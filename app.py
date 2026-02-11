#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
住宅設備構成品リスト編集Webアプリ（Streamlit）
"""
import streamlit as st
import pandas as pd
from st_aggrid import AgGrid, GridOptionsBuilder, GridUpdateMode, DataReturnMode
from data_loader import create_master_mapping, load_transaction_data, get_variant_column_names
from logic_handler import build_parent_child_map, update_children, is_logic_row
from excel_writer import create_temp_excel
import os


# ページ設定
st.set_page_config(
    page_title="住宅設備構成品リスト編集ツール",
    page_icon="🏠",
    layout="wide"
)


def initialize_session_state():
    """セッション状態の初期化"""
    if 'df' not in st.session_state:
        st.session_state.df = None
    if 'code_to_name' not in st.session_state:
        st.session_state.code_to_name = None
    if 'name_to_code' not in st.session_state:
        st.session_state.name_to_code = None
    if 'parent_child_map' not in st.session_state:
        st.session_state.parent_child_map = None
    if 'original_file_path' not in st.session_state:
        st.session_state.original_file_path = None
    if 'item_groups' not in st.session_state:
        st.session_state.item_groups = None


def load_data(file_path: str):
    """データの読み込みと初期化"""
    with st.spinner('データを読み込んでいます...'):
        # マスターデータの読み込み
        code_to_name, name_to_code = create_master_mapping(file_path)
        st.session_state.code_to_name = code_to_name
        st.session_state.name_to_code = name_to_code

        # トランザクションデータの読み込み
        df = load_transaction_data(file_path, code_to_name)
        st.session_state.df = df

        # 親子関係マップの構築
        parent_child_map = build_parent_child_map(df)
        st.session_state.parent_child_map = parent_child_map

        # 元のファイルパスを保存
        st.session_state.original_file_path = file_path

        st.success(f'データを読み込みました: {len(df)}行、{len(parent_child_map)}個のLOGICグループ')


def create_aggrid_config(df: pd.DataFrame, code_to_name: dict) -> GridOptionsBuilder:
    """AgGridの設定を作成"""
    gb = GridOptionsBuilder.from_dataframe(df)

    # 全ての列を編集不可に設定（デフォルト）
    gb.configure_default_column(editable=False, filterable=True, sortable=True)

    # 表示しない列
    gb.configure_column('row_number', hide=True)

    # 表示のみの列
    gb.configure_column('logic_name', header_name='区分(ロジック名)', width=150, pinned='left')
    gb.configure_column('part_number', header_name='品番', width=120, pinned='left')
    gb.configure_column('process_code', header_name='加工コード', width=120)

    # 変動要因列（編集可能、プルダウン）
    variant_cols = get_variant_column_names()

    # 全ての表示名を選択肢として取得
    all_display_names = sorted(list(set(code_to_name.values())))

    for i, col in enumerate(variant_cols, start=1):
        gb.configure_column(
            col,
            header_name=f'変動要因{i}.0',
            width=200,
            editable=True,
            cellEditor='agSelectCellEditor',
            cellEditorParams={
                'values': all_display_names
            }
        )

    # グリッドオプション
    gb.configure_grid_options(
        enableRangeSelection=True,
        rowSelection='single',
        suppressRowClickSelection=False,
        onCellValueChanged=True,  # セル変更イベントを有効化
    )

    return gb


def main():
    """メインアプリケーション"""
    initialize_session_state()

    # タイトル
    st.title('🏠 住宅設備構成品リスト編集ツール')
    st.markdown('---')

    # サイドバー
    with st.sidebar:
        st.header('📁 ファイル操作')

        # デフォルトファイルの使用
        if os.path.exists('20260119_HL3.xlsm'):
            if st.button('デフォルトファイルを読み込む', use_container_width=True):
                load_data('20260119_HL3.xlsm')
                st.rerun()

        # ファイルアップロード
        uploaded_file = st.file_uploader(
            'または、Excelファイルをアップロード',
            type=['xlsm', 'xlsx']
        )

        if uploaded_file is not None:
            # 一時ファイルに保存
            temp_path = f'temp_{uploaded_file.name}'
            with open(temp_path, 'wb') as f:
                f.write(uploaded_file.read())

            if st.button('アップロードしたファイルを読み込む', use_container_width=True):
                load_data(temp_path)
                st.session_state.original_file_path = temp_path
                st.rerun()

        st.markdown('---')

        # 統計情報
        if st.session_state.df is not None:
            st.header('📊 データ統計')
            df = st.session_state.df
            parent_child_map = st.session_state.parent_child_map

            st.metric('総行数', len(df))
            st.metric('LOGICグループ数', len(parent_child_map))

            # LOGICグループの詳細
            with st.expander('LOGICグループの詳細'):
                for parent_idx, child_indices in parent_child_map.items():
                    logic_name = df.loc[parent_idx, 'logic_name']
                    st.write(f'**{logic_name}**: {len(child_indices)}件の子行')

    # メインコンテンツ
    if st.session_state.df is None:
        st.info('左側のサイドバーからExcelファイルを読み込んでください。')
        st.markdown("""
        ### 使い方
        1. **ファイル読み込み**: デフォルトファイルまたはアップロードしたファイルを読み込む
        2. **データ編集**: 変動要因列のセルをクリックし、プルダウンから値を選択
        3. **LOGIC連動**: LOGIC行（親行）を編集すると、同じグループの子行も自動更新
        4. **ダウンロード**: 編集完了後、Excelファイルをダウンロード

        ### 機能
        - 記号を日本語表示名に自動変換
        - プルダウン選択による入力ミス防止
        - LOGIC行と子行の自動連動更新
        """)
        return

    df = st.session_state.df

    # データグリッドの表示
    st.header('📝 構成品リスト編集')

    # LOGIC行をハイライト表示するための説明
    st.info('💡 **LOGIC行（親行）**: 品番列が「LOGIC」の行。この行を編集すると、同じロジック名を持つ子行も自動的に更新されます。')

    # AgGridの設定
    gb = create_aggrid_config(df, st.session_state.code_to_name)
    grid_options = gb.build()

    # AgGridの表示
    grid_response = AgGrid(
        df,
        gridOptions=grid_options,
        height=600,
        update_mode=GridUpdateMode.VALUE_CHANGED,
        data_return_mode=DataReturnMode.FILTERED_AND_SORTED,
        fit_columns_on_grid_load=False,
        allow_unsafe_jscode=True,
        enable_enterprise_modules=False,
        theme='streamlit'
    )

    # 編集されたデータを取得
    updated_df = pd.DataFrame(grid_response['data'])

    # データの変更を検知して連動更新
    if not updated_df.equals(st.session_state.df):
        # 変更された行を特定
        for idx in updated_df.index:
            if idx in st.session_state.df.index:
                # LOGIC行かチェック
                if is_logic_row(updated_df, idx):
                    # 変更された列を特定
                    variant_cols = get_variant_column_names()
                    for col in variant_cols:
                        if col in updated_df.columns and col in st.session_state.df.columns:
                            old_value = st.session_state.df.loc[idx, col]
                            new_value = updated_df.loc[idx, col]

                            if old_value != new_value:
                                # 連動更新を実行
                                updated_df = update_children(
                                    updated_df,
                                    idx,
                                    col,
                                    new_value,
                                    st.session_state.parent_child_map
                                )
                                st.success(f'LOGIC行（インデックス{idx}）の変更を子行に反映しました')

        # 更新されたDataFrameをセッション状態に保存
        st.session_state.df = updated_df
        st.rerun()

    # ダウンロードボタン
    st.markdown('---')
    st.header('💾 ダウンロード')

    col1, col2 = st.columns([3, 1])

    with col1:
        st.write('編集が完了したら、Excelファイルをダウンロードしてください。')

    with col2:
        if st.button('📥 Excelファイルをダウンロード', use_container_width=True, type='primary'):
            with st.spinner('Excelファイルを生成中...'):
                try:
                    # 一時ファイルを作成
                    temp_excel_path = create_temp_excel(
                        st.session_state.original_file_path,
                        st.session_state.df,
                        st.session_state.name_to_code
                    )

                    # ファイルを読み込み
                    with open(temp_excel_path, 'rb') as f:
                        excel_data = f.read()

                    # ダウンロードボタン
                    st.download_button(
                        label='📥 ダウンロード開始',
                        data=excel_data,
                        file_name='構成品リスト_編集済み.xlsm',
                        mime='application/vnd.ms-excel.sheet.macroEnabled.12',
                        use_container_width=True
                    )

                    st.success('ダウンロード準備完了！')

                    # 一時ファイルを削除
                    if os.path.exists(temp_excel_path):
                        os.remove(temp_excel_path)

                except Exception as e:
                    st.error(f'エラーが発生しました: {str(e)}')


if __name__ == '__main__':
    main()
