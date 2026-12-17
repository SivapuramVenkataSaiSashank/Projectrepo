# PulseMind AI

PulseMind turns multilingual customer feedback into prioritized product issues. It recalls business decisions from Hindsight, shows the evidence behind suggested actions, and lets a product manager verify outcomes that will inform future recommendations.

## Run locally

Requires Python 3.11 or newer. From PowerShell in the repository:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` with your Groq API key, Hindsight API base URL, and Hindsight API key if required. Set `HINDSIGHT_BANK` to a dedicated, initially empty bank for the QuickBite demo. Use the API URL listed in your Hindsight Cloud workspace or `http://localhost:8888` for a local Hindsight server. Provision the bank before running the demo if your instance requires it.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Use a dedicated deployment, database, and Hindsight credentials per organization. The app is a single-workspace prototype with no user authentication. Keep it on a trusted network, and remove personal or confidential data before sending feedback to providers. Groq receives feedback text during analysis and current feedback plus recalled evidence during recommendations. Hindsight receives selected severe complaints and manager-verified outcomes when you sync.

## Live customer feedback

Keep the dashboard running on localhost:8501. In two additional PowerShell terminals in this folder, run one command per terminal.

```powershell
.\.venv\Scripts\python.exe -m streamlit run customer.py --server.port 8502 --server.address 127.0.0.1
.\.venv\Scripts\python.exe live.py
```

Open http://localhost:8502 for customer input. Overview shows new submissions within a few seconds. The worker analyzes each submission with Groq, recalls Hindsight evidence for complaints, and creates drafts for human approval. It retries provider failures after one minute and periodically syncs pending history and verified outcomes to Hindsight. Run one worker per workspace. Use a separate database and bank for a real pilot. Keep the management dashboard private.

## Demo

1. Click **Load QuickBite sample** to load 360 labeled synthetic records across five language variants, three releases, and seven historical corrective actions.
2. In **Memory explorer**, click **Sync next 20 experiences**. Confirm the write count, then recall past payment investigations. The sample includes a checkout redesign that failed and a gateway timeout change that helped.
3. Open **Emerging issues** and inspect the observed payment spike against the preceding three weeks. The issue card shows contributing feedback and the priority score inputs.
4. Use **Product intelligence** to investigate the payment issue. Check the cited feedback and Hindsight evidence. Save a draft, then approve and implement it in **Action center**.
5. Compare the 14-day outcome windows, enter a manager-verified observation, and sync the outcome in **Memory explorer**. Restart Streamlit and recall the outcome from the same bank.
6. Run a paired scenario in **Evaluation lab**. Both arms use the same model, prompt, current feedback, and schema. Memory ON adds recall. Inspect the answers and check whether the cited evidence supports the recommended action.

## Architecture

```mermaid
flowchart TD
    A["Feedback import"] --> B["Groq structured analysis"]
    B --> C["SQLite feedback and trends"]
    C --> D["Evidence-backed recommendation"]
    H["Hindsight memory bank"] -->|"Recall"| D
    H -->|"Reflect"| R["Memory explorer"]
    D --> E["Human approval and implementation"]
    E --> F["Outcome review"]
    F --> Q["SQLite sync queue"]
    Q -->|"Retain"| H
```

SQLite stores application records and pending transmissions. Recommendations retrieve historical context from Hindsight. Retain writes use stable document IDs, so an interrupted sync can retry without creating a second document. Memory OFF bypasses the Hindsight call. Hypotheses remain separate from manager-confirmed causes.

The issue score weights severity, frequency, growth, customer impact, and recurrence at 30%, 25%, 20%, 15%, and 10%. Relative growth uses a floor of one baseline complaint. The release and action comparisons exclude the event day and show complaint rates and ratings with their denominators.

## Evaluation

```powershell
python -m unittest discover -s tests -v
python evaluate.py --limit 4
```

The paired evaluator requires live Groq and Hindsight. Omit `--limit` to run all 20 held-out scenarios. It emits a JSON line per completed pair. Reference-term checks, cited memory relevance, and failed-action avoidance are automatic indicators. A reviewer should also score each pair against the recommended verification step and evidence quality. Latency includes recall in the Memory ON arm. Run against a dedicated bank seeded only with the demo experience set for repeatable comparisons. No live results are prefilled.

## Hackathon submission

- Each participant must use Band AI desktop. Follow the organizer's content guide for each participant's article, social post, and video.
- Record a working demo video and prepare the live walkthrough above. Show a failed action, a successful action, paired recommendations, and recall after a verified outcome.
- Use [Hindsight Cloud](https://ui.hindsight.vectorize.io/) or the open-source server. The event brief provides the code `MEMHACK1218` for the Cloud billing section after registration.
- Refer to the [Hindsight Python client](https://hindsight.vectorize.io/sdks/python), [Groq structured output docs](https://console.groq.com/docs/structured-outputs), and [Band AI](https://www.band.ai/).
