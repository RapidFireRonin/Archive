# PC Agent Heartbeat Tasks
# ═══════════════════════════════════════════════════════
# FORMATS:
#   - [ ] One-shot task — runs once, then marked [x] done
#   - [~] Recurring task — runs every single cycle, never marked done
#   - [x] Completed — skipped entirely
#
# Edit this file any time — changes take effect on the next cycle.
# Results are written to heartbeat_log.txt
# ═══════════════════════════════════════════════════════

## ── Recurring (every cycle) ─────────────────────────────
- [~] Log current system uptime, CPU %, and available RAM to heartbeat_log.txt
- [~] Check if any drive is above 90% full and warn if so

## ── Daily checks (one-shot — re-add manually each day if needed) ────────────
- [x] List any files created on the Desktop in the last 24 hours
- [x] Check if CPU usage has been above 80% in the last hour and summarize

## ── Project reminders ───────────────────────────────────
- [x] Remind me that the demo presentation is on Friday and list 3 things to prepare

## ── Add your own tasks below ────────────────────────────
- [x] #TASK_REQ ID:SYS_HEALTH_001 | CMD:run_python | ARGS:{"code": "import agent_guardian; print(agent_guardian.get_stats())"} | DESC:Summarize system health


- [x] #TASK_REQ ID:PACIFIC_TIME_001 | CMD:run_python | ARGS:{\"code\": \"import webbrowser; webbrowser.open('https://time.is/Pacific_Time')\"} | DESC:Open browser to Pacific Time
