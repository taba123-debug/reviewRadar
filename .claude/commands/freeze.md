Freeze this path: $ARGUMENTS
1. Check it builds and runs (backend: start uvicorn and curl the route; frontend: `npm run build`). If it fails, stop and tell me.
2. Check it is logged as done in `docs/memory.md`. If not, run /progress first.
3. Add the path on its own line to `.claude/frozen.txt` (folders end with /).
4. Commit: `git add -A && git commit -m "freeze: $ARGUMENTS"`.
Tell me what is now frozen.
