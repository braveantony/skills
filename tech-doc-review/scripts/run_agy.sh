#!/usr/bin/env bash
# 用 agy（Antigravity CLI）擔任一個審核者：在唯讀的計畫模式下讀取工作資料夾裡的檔案，把報告印到輸出檔。
# 用法：run_agy.sh <工作資料夾> <提示檔> <輸出檔> [模型，預設 gemini-4-neon-medium]
# 輸出：<輸出檔>（報告）、<輸出檔>.err（錯誤與結束碼）、<輸出檔>.log（agy 的紀錄）、.start／.end（開始與結束時間，epoch 秒）
# 注意：
# - 工作資料夾只放要給它看的檔案（副本），不要直接指向 repo，避免讀到私人資料。
# - 提示檔是命令列參數，單一參數上限 128 KB；文件本身放在工作資料夾讓它讀，不要內嵌在提示裡。
# - 停止時用 pkill -f 指定獨特的字串，不要和這支腳本自己的指令列相同。
set -u
WS=$1; PROMPT=$2; OUT=$3; MODEL=${4:-gemini-4-neon-medium}
export PATH=$HOME/.local/bin:$PATH
cd "$WS" || { echo "找不到工作資料夾：$WS" >&2; exit 1; }
date +%s > "$OUT.start"
agy --print "$(cat "$PROMPT")" --model "$MODEL" --mode plan --add-dir "$WS" \
    --print-timeout 1700s --log-file "$OUT.log" > "$OUT" 2> "$OUT.err"
echo "exit=$?" >> "$OUT.err"
date +%s > "$OUT.end"
