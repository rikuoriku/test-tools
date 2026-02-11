// グローバル変数
let dataTable = null;
let tableData = [];
let masterOptions = [];
let currentEditCell = null;

// ステータス更新
function updateStatus(message, type = 'default') {
    const status = $('#status');
    status.text(message);
    status.removeClass('loading success error');
    if (type !== 'default') {
        status.addClass(type);
    }
}

// ローディング表示
function showLoading(message = '処理中...') {
    const overlay = $(`
        <div class="loading-overlay">
            <div class="loading-spinner">
                <div class="spinner"></div>
                <div>${message}</div>
            </div>
        </div>
    `);
    $('body').append(overlay);
}

function hideLoading() {
    $('.loading-overlay').remove();
}

// データ読み込み
$('#loadBtn').on('click', function() {
    updateStatus('データを読み込んでいます...', 'loading');
    showLoading('Excelファイルを読み込んでいます...');

    $.ajax({
        url: '/api/load',
        method: 'POST',
        success: function(response) {
            if (response.success) {
                updateStatus(`読み込み完了: ${response.row_count}行`, 'success');
                $('#rowCount').text(response.row_count);
                $('#logicGroupCount').text(response.logic_group_count);

                // データとマスターデータを取得
                loadTableData();
            } else {
                updateStatus('エラー: ' + response.error, 'error');
                alert('エラー: ' + response.error);
            }
            hideLoading();
        },
        error: function(xhr) {
            updateStatus('読み込みエラー', 'error');
            alert('エラーが発生しました: ' + xhr.responseText);
            hideLoading();
        }
    });
});

// テーブルデータの取得と表示
function loadTableData() {
    showLoading('テーブルを構築しています...');

    // データとマスターデータを並行取得
    Promise.all([
        $.ajax({url: '/api/data', method: 'GET'}),
        $.ajax({url: '/api/master', method: 'GET'})
    ]).then(function([dataResponse, masterResponse]) {
        if (dataResponse.success && masterResponse.success) {
            tableData = dataResponse.data;
            masterOptions = masterResponse.display_names;

            renderTable();
            $('#downloadBtn').prop('disabled', false);
        }
        hideLoading();
    }).catch(function(error) {
        alert('データの取得に失敗しました');
        hideLoading();
    });
}

// テーブルの描画
function renderTable() {
    // 既存のテーブルを破棄
    if (dataTable) {
        dataTable.destroy();
    }

    // DataTablesの初期化
    dataTable = $('#dataTable').DataTable({
        data: tableData,
        columns: [
            { data: 'logic_name', title: '区分(ロジック名)' },
            { data: 'part_number', title: '品番' },
            { data: 'process_code', title: '加工コード' },
            { data: 'BO', title: '変動要因1.0' },
            { data: 'BP', title: '変動要因2.0' },
            { data: 'BQ', title: '変動要因3.0' },
            { data: 'BR', title: '変動要因4.0' },
            { data: 'BS', title: '変動要因5.0' },
            { data: 'BT', title: '変動要因6.0' },
            { data: 'BU', title: '変動要因7.0' },
            { data: 'BV', title: '変動要因8.0' },
            { data: 'BW', title: '変動要因9.0' },
            { data: 'BX', title: '変動要因10.0' }
        ],
        paging: false,
        scrollX: true,
        scrollY: '500px',
        scrollCollapse: true,
        order: [[0, 'asc']],
        createdRow: function(row, data, dataIndex) {
            // LOGIC行をハイライト
            if (data.part_number === 'LOGIC') {
                $(row).addClass('logic-row');
            }

            // 変動要因列（BO-BX）を編集可能にする
            const editableCols = ['BO', 'BP', 'BQ', 'BR', 'BS', 'BT', 'BU', 'BV', 'BW', 'BX'];
            editableCols.forEach((col, idx) => {
                const colIndex = idx + 3; // 最初の3列（logic_name, part_number, process_code）をスキップ
                $(row).find('td').eq(colIndex).addClass('editable');
            });
        },
        language: {
            "emptyTable": "データがありません",
            "info": "_TOTAL_ 件中 _START_ から _END_ まで表示",
            "infoEmpty": "0 件中 0 から 0 まで表示",
            "infoFiltered": "（全 _MAX_ 件より抽出）",
            "lengthMenu": "_MENU_ 件表示",
            "loadingRecords": "読み込み中...",
            "processing": "処理中...",
            "search": "検索:",
            "zeroRecords": "一致するレコードがありません",
            "paginate": {
                "first": "先頭",
                "last": "最終",
                "next": "次",
                "previous": "前"
            }
        }
    });

    // セル編集のイベントハンドラ
    $('#dataTable tbody').on('dblclick', 'td.editable', function() {
        startEdit(this);
    });

    updateStatus('編集可能です（セルをダブルクリック）', 'success');
}

// セル編集開始
function startEdit(cell) {
    const $cell = $(cell);

    // 既に編集中の場合は終了
    if (currentEditCell) {
        finishEdit();
    }

    const rowIndex = dataTable.row($cell.closest('tr')).index();
    const colIndex = $cell.index();
    const currentValue = $cell.text();

    // 列名を取得
    const columns = ['logic_name', 'part_number', 'process_code', 'BO', 'BP', 'BQ', 'BR', 'BS', 'BT', 'BU', 'BV', 'BW', 'BX'];
    const columnName = columns[colIndex];

    // プルダウンを作成
    const $select = $('<select class="inline-select"></select>');

    // 現在の値を最初に追加
    if (currentValue && currentValue.trim()) {
        $select.append(`<option value="${currentValue}" selected>${currentValue}</option>`);
    }

    // マスターデータの選択肢を追加
    masterOptions.forEach(function(option) {
        if (option !== currentValue) {
            $select.append(`<option value="${option}">${option}</option>`);
        }
    });

    // セルの内容を置き換え
    $cell.html($select);
    $select.focus();

    // 現在の編集情報を保存
    currentEditCell = {
        cell: $cell,
        rowIndex: rowIndex,
        columnName: columnName,
        originalValue: currentValue
    };

    // 変更イベント
    $select.on('change', function() {
        const newValue = $(this).val();
        saveEdit(newValue);
    });

    // フォーカスを失った時の処理
    $select.on('blur', function() {
        setTimeout(function() {
            if (currentEditCell) {
                finishEdit();
            }
        }, 200);
    });

    // Escapeキーでキャンセル
    $select.on('keydown', function(e) {
        if (e.key === 'Escape') {
            cancelEdit();
        }
    });
}

// 編集を保存
function saveEdit(newValue) {
    if (!currentEditCell) return;

    const { cell, rowIndex, columnName, originalValue } = currentEditCell;

    // 値が変わっていない場合は何もしない
    if (newValue === originalValue) {
        finishEdit();
        return;
    }

    // サーバーに更新を送信
    $.ajax({
        url: '/api/update',
        method: 'POST',
        contentType: 'application/json',
        data: JSON.stringify({
            row_index: rowIndex,
            column: columnName,
            new_value: newValue
        }),
        success: function(response) {
            if (response.success) {
                // ローカルデータを更新
                tableData[rowIndex][columnName] = newValue;

                // LOGIC行の場合、子行も更新
                if (response.is_logic && response.child_indices) {
                    response.child_indices.forEach(function(childIdx) {
                        if (childIdx < tableData.length) {
                            tableData[childIdx][columnName] = newValue;
                        }
                    });

                    // テーブル全体を再描画（子行も更新するため）
                    dataTable.clear().rows.add(tableData).draw(false);

                    updateStatus(`LOGIC連動: ${response.child_indices.length}件の子行を更新`, 'success');
                } else {
                    // セルの表示を更新
                    cell.text(newValue);
                    updateStatus('更新しました', 'success');
                }

                finishEdit();
            } else {
                alert('更新エラー: ' + response.error);
                cancelEdit();
            }
        },
        error: function(xhr) {
            alert('更新エラー: ' + xhr.responseText);
            cancelEdit();
        }
    });
}

// 編集を終了
function finishEdit() {
    if (!currentEditCell) return;

    const { cell, originalValue } = currentEditCell;
    const $select = cell.find('select');

    if ($select.length > 0) {
        const finalValue = $select.val() || originalValue;
        cell.text(finalValue);
    }

    currentEditCell = null;
}

// 編集をキャンセル
function cancelEdit() {
    if (!currentEditCell) return;

    const { cell, originalValue } = currentEditCell;
    cell.text(originalValue);
    currentEditCell = null;
}

// ダウンロード
$('#downloadBtn').on('click', function() {
    updateStatus('Excelファイルを生成中...', 'loading');
    showLoading('Excelファイルを生成しています...');

    window.location.href = '/api/download';

    setTimeout(function() {
        updateStatus('ダウンロード完了', 'success');
        hideLoading();
    }, 2000);
});

// 初期化
$(document).ready(function() {
    console.log('構成品リスト編集ツール (Flask版) 起動');
});
