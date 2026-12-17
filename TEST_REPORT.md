# PulseMind AI acceptance run | 17 December 2026

## Live application

The existing Streamlit servers on 8501 and 8502 reached the configured providers. The isolated command shell could neither resolve the provider hosts nor start replacement listeners (Windows 10013). Its separate CLI attempt returned 20 Groq connection errors and 20 Hindsight DNS failures. Those are excluded from the browser results.

All eight navigation targets displayed their headings in the browser. Streamlit AppTest also rendered all eight against 360 sample rows. These are navigation checks, not coverage of every control.

Four QA17 submissions through the customer form reached Complete without manual ingestion. The stored results matched expected labels in all four cases.

|Receipt prefix|Language|Sentiment|Category|
|---|---|---|---|
|729d2f90|English-Telugu|Negative|Payment|
|0981f3fb|Hindi|Positive|Delivery|
|970f9fee|Telugu|Positive|Delivery|
|bbbe9a4d|English|Positive|Delivery|

The payment complaint produced a High draft with the matching reference. The tester used the manager controls to approve, mark implemented and verify a synthetic Inconclusive outcome. No payment fix was deployed. Both complaint and outcome showed synced. Recall returned the matching feedback document. Reflection in a fresh browser session identified the inconclusive assessment and lack of measured impact. This demonstrates retrieval, not a measured improvement from learning. Two fresh AppTest Python processes (7460 and 21240) reopened the verified ticket and both sync flags. The tester exercised the approval controls. No independent human review was performed.

## Paired evaluation

The running demo bank included synthetic history and QA17 records. Results are operational checks, not an uncontaminated ablation. The initial individual scenario 1 run rejected missing citations. After adding a bounded correction retry it completed in 3.04 s OFF and 5.01 s ON. First pass completed 35/40. Groq rate limited ON for 3, 4, 5, 20 and OFF for 8. Retrying only failed modes reached 39/40. A second retry of scenario 4 ON reached 40/40. Timings exclude prior failed attempts. The table below uses the separate batch only. Latency includes recall for ON. Term and category matches are automatic proxies, not human judgments.

- OFF completed 20/20. Mean 7.08 s. Reference term in 8 responses. Category-matched memory cited in 0 responses.
- ON completed 20/20. Mean 30.47 s. Reference term in 16 responses. Category-matched memory cited in 18 responses.

|Scenario|OFF seconds or error|ON seconds or error|
|---|---|---|
|1|2.07|26.76|
|2|2.28|17.84|
|3|12.41|4.94|
|4|1.7|32.16|
|5|1.68|5.13|
|6|1.8|10.88|
|7|10.54|39.89|
|8|1.93|36.37|
|9|3.14|40.86|
|10|9.29|42.2|
|11|11.43|33.8|
|12|13.83|38.16|
|13|9.09|42.62|
|14|6.97|35.03|
|15|11.92|36.07|
|16|7.98|36.04|
|17|6.44|40.22|
|18|11.12|35.45|
|19|7.91|39.05|
|20|8.16|15.96|

## Regression checks

Nine tests passed with the project virtual environment using `python -m unittest discover -s tests`. Local checks include invalid forms and imports, duplicate IDs, workflow ordering, retry scheduling, persistence after reopening SQLite, citation rejection and correction. Controlled failures use test doubles and do not count as provider successes. No credentials or database are included.

## Restart retest | 17 December 2026

**PASS for 2/2 controlled startup cycles** using the same project, virtual environment and configured SQLite store. The shell could bind alternate loopback ports 18501 and 18502. The original 8501/8502 instances were left running.

|Cycle|Dashboard PID|Customer PID|Worker PID|Result|
|---|---|---|---|---|
|Before stop|26972|13508|27024|Pass|
|After restart|32320|32144|10924|Pass|

The test terminated all three controlled processes and waited for their exit before relaunch. Both HTTP health endpoints returned OK on each cycle. Streamlit WebSocket requests rendered the customer form and Action center with QA17 and Verified visible in the response. The worker remained alive through each check. SQLite retained both synced QA17 records and all 40 successful mode results.

The restart test verifies local persistence. The cloud reflection check ran separately in a new browser session. This does not establish fresh cloud access from the isolated restarted processes or a restart of the original deployment. The synthetic outcome does not demonstrate a production payment fix.
