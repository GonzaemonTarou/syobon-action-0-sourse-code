@echo off
chcp 65001 > nul
setlocal enabledelayedexpansion

:: ==========================================
:: 設定エリア
:: ==========================================
set SCRIPT_NAME=main.py
set EXE_NAME=syobon-action-0
set ICON_NAME=app_icon.ico
:: ==========================================

echo ==========================================
echo  PyInstaller ビルド処理を開始します
echo ==========================================
echo.

:: Pythonスクリプトの存在確認
if not exist "%SCRIPT_NAME%" (
    echo [エラー] %SCRIPT_NAME% が見つかりません。
    pause
    exit /b
)

:: オプションの組み立て
:: --noconsole (または -w) で黒い画面を非表示にします
set OPTIONS=--onefile --noconsole --clean

:: 出力ファイル名の指定
if not "%EXE_NAME%"=="" (
    set OPTIONS=%OPTIONS% --name="%EXE_NAME%"
)

:: アイコンの指定（ファイルが存在する場合のみ）
if not "%ICON_NAME%"=="" (
    if exist "%ICON_NAME%" (
        set OPTIONS=%OPTIONS% --icon="%ICON_NAME%"
    ) else (
        echo アイコンファイル %ICON_NAME% が見つからないため無視します。
    )
)

:: ビルド実行
echo 実行コマンド: pyinstaller %OPTIONS% "%SCRIPT_NAME%"
echo.
pyinstaller %OPTIONS% "%SCRIPT_NAME%"

:: 結果確認
if %ERRORLEVEL% equ 0 (
    echo.
    echo ==========================================
    echo  ビルドが正常に完了しました。
    echo  dist フォルダ内の EXE を起動して確認してください。
    echo ==========================================
) else (
    echo.
    echo ==========================================
    echo  [エラー] ビルド中に問題が発生しました。
    echo ==========================================
)

pause
