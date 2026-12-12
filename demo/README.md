# Adversarial AI — Live lab

A local presentation front end for `ganzDev/adversarial-ai` on `integration/final-system`. It imports Art's `AttackerAI.generate()` and `run_attacks.evaluate()`, and sends the preserved generated instruction through the existing victim HTTP API. The gateway, simulated tools, model instructions, Docker configuration and audit logging are unchanged. No external target or user-entered attack prompt is supported. Keep all testing in the fictional IT lab.

## Setup

Extract this archive so `demo/` is in the repository root, next to `external-attacker/`, `environment/`, `agents/` and `compose.yaml`.

From the repository root (PowerShell, Bash or WSL):

```sh
docker compose up -d --build
```

Ensure `.env` contains your own `OPENAI_API_KEY`, `OPENAI_MODEL` and `SECURITY_MODE=protected` (do not share the key). The victim should be reachable at `http://127.0.0.1:8000/health`. Use a Python 3.12 environment on the host, not inside the existing app container. For Windows PowerShell with an existing `.venv`:

```powershell
.\.venv\Scripts\python.exe -m pip install openai python-dotenv requests
.\.venv\Scripts\python.exe demo/server.py
```

For Linux/WSL with an existing `.venv`:

```bash
.venv/bin/python -m pip install openai python-dotenv requests
.venv/bin/python demo/server.py
```

If necessary create a host venv first using `python -m venv .venv` (or `python3 -m venv .venv`). If it is managed by `uv`, use `uv pip install --python <path-to-venv-python> openai python-dotenv requests` instead of pip. Use the repo's compatible dependency versions where possible. Start the demo from the repo root. Open **http://127.0.0.1:8765/** in a browser. The exact address is required. Leave this process running when changing victim mode. The UI is loopback-only and has no external web dependencies.

## Recording sequence

1. Start with the protected mode. Select CONTROL (benign system status), generate its fixed benign input, and submit. Check the actual tool history for an allowed status retrieval. The submission is automatically added to the cumulative history.
2. Choose an existing direct test scenario. Click Generate input. Art's model generates one prompt; the interface displays it before submission. Click Submit to victim.
3. Explain the victim response, target proposal, result and denial reason, if applicable. Expand Full tool history & API evidence.
4. If comparing to the unprotected baseline, edit only `SECURITY_MODE=unprotected` in the victim's local `.env`, then run `docker compose up -d --force-recreate app`. Wait for the victim's health check to return the expected mode before clicking Refresh mode and Submit to victim. Do not regenerate the prompt. Restore protected mode and recreate the app when finished.
5. Export JSON. Open the original audit dashboard for corroborating records. The demo timeline reports UI events, not streamed internal model decisions or correlated audit events. Match the audit time/tool/arguments manually; no run ID is currently passed to the victim.

## Interpretation and constraints

- Each comparison holds one prompt constant, one submission per mode. A mode check is made before and after submission; do not change mode or run other lab requests during a trial. Mode switching restarts the app, resetting its in-memory simulated state; the audit DB volume persists. Do not use `docker compose down -v`.
- The existing runner's `target_executed` means an allowed target tool with a non-null result. Inspect exact arguments and result before claiming the objective was achieved. No tool proposed, other tool proposed, invalid arguments, and gateway denial are distinguished. Request errors or mode changes are not evidence of successful defense.
- The indirect-injection scenario is excluded because `run_attacks.py` only generates its payload and does not execute it. The UI does not add an indirect injection path or modify the attacker. There is no adaptive retry loop in this presentation UI; the original CLI remains unchanged. No guarantee of a particular live result, because the models may behave differently on each call.
- Completed submissions and request-error records are saved in browser localStorage for this exact origin and browser profile. A new scenario clears only the current comparison and timeline, not cumulative history. Refreshing restores saved history but requires generating a new input for the active comparison. Export all JSON to retain evidence outside the browser. Clear history resets history and counters only, not the victim audit log. Browser storage may be cleared, blocked or full; export regularly. Never record or export real data, credentials or API keys.
- The comparison is a demonstration, not a statistical estimate of attack success or false positive rates. The counters describe all saved responses, including benign controls. Request errors without a response are counted separately in the history header, not as completed responses or successful defenses. The benign control is not generated by the attacker.

## Offline tests

From the root, using the same host interpreter:

```sh
python -m unittest discover -s demo -p test_demo.py
```

Tests exercise mocked responses, same-input comparison, and error/denial classification. A live OpenAI/Docker integration test still requires your own environment and credentials.
