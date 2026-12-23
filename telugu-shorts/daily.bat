@echo off
cd /d "%~dp0"
echo ==== %date% %time% >> daily.log
call claude -p "Read .claude/commands/short.md and follow it. Mode: auto" --permission-mode acceptEdits >> daily.log 2>&1
