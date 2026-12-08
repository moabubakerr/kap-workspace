## Command rules
- Do not run inline Python (`python -c "..."` or `python -`). Write a script file in `scripts/` and run it instead.
- Do not start uvicorn or other servers repeatedly. Ask me to start or restart them.
- Do not run import checks or config checks just to verify your changes. Use pytest.
- Batch checks into a single command where possible.
- Endpoint security (SOC) flags new executables. Do not install or run new binaries or CLI tools (`uv tool`, `uvx`, `pipx`, `npx`, downloaded exes) without asking. Do not create new virtual environments; use the existing project venv. Prefer `pytest` and `scripts/` over ad-hoc executables.
