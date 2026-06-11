Cleanup Command Center
======================

Purpose
-------
This is the local cleanup command app for scanning a location, exporting evidence for Codex, importing Codex-approved plans, executing safe moves, and keeping a living whole-system cleanup map.
It does not permanently delete files.

Workflow
--------
1. Click Browse and choose a folder, drive root, Desktop, Downloads, or project folder.
2. Click Scan.
3. Review the table. Scanner hints are evidence, not final decisions.
4. Click Export For Codex when you want Codex to reason through the section with full context.
5. Import Codex Plan JSON after Codex prepares a plan.
6. Select individual items only when you want to add a manual note or stage something for Delete Review.
7. Click Dry Run first.
8. Click Execute Approved Moves only when the plan looks right.

Safety
------
- Only files marked Approve can be staged.
- Only top-level loose-file candidates are moved.
- Files are moved into an "Organized Staging - YYYYMMDD-HHMMSS" folder inside the selected work folder.
- Items staged as delete candidates are moved to Desktop\Delete Review, never permanently deleted.
- Every dry run/execution writes a manifest.
- Real execution writes an undo.ps1 script.
- Business/CPR files are blocked unless the review note includes: backup confirmed

System Memory
-------------
- Cleanup System Plan.md is saved on the Desktop for easy reference.
- Cleanup System Plan.json is the machine-readable version of that plan.
- cleanup_doctrine.json stores the rules Codex and the app should follow.
- logs\activity.jsonl records scans, evidence exports, imports, and executions.
