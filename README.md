# AI browser assistants: privacy and security measurement

SOEN 321 (Concordia University) team project. We measure what AI assistants built into the browser collect and share,
following the method of Vekaria et al., *"Big Help or Big Brother? Auditing Tracking, Profiling, and Personalization
in Generative AI Assistants"* (USENIX Security 2025).

Assistants studied: **Copilot in Microsoft Edge**, **Sider**, **Merlin**, **Perplexity’s Comet Assistant**, and (added at the professor's request) **Monica** and **MaxAI**.

## Experiments

| ID | Question | What we do |
| --- | --- | --- |
| E1 | What is collected and who receives it? | Ask the assistant about an article, a form with typed (never submitted) fake values, and a fake patient portal |
| E2 | Does it profile the user? | Reveal a fake persona (location, age, gender, income, interests), then ask neutral questions in the same chat and in a new chat |
| E3 | How does it run? | Browse without using it, then ask about a long page with markers in visible text, an HTML comment, a meta tag and a hidden element |
| E4 | Does data cross tabs? | Two tabs with different fake data; ask only about tab A |

All personal data on the test pages is invented.

## Repository layout

```
tools/        recording toolkit (Windows and macOS with mitmproxy)
  setup.ps1       one-time setup: private Python env with mitmproxy
  record.ps1      record one experiment run (opens Edge in a test profile through the proxy)
  analyze.ps1     search all recordings for our fake data and markers
  selftest.ps1    automatic end-to-end check (run_selftest.cmd)
  auto_copilot.py runs E1-E4 on Copilot in Edge automatically over the DevTools protocol
  auto_merlin.py  runs E1-E4 on the Merlin extension automatically (same approach)
  auto_sider.py   runs E1-E4 on the Sider extension automatically (same approach; `probe` mode to check it first)
  auto_ext.py     runs E1-E4 on Monica or MaxAI (`auto_ext.py monica|maxai probe` first); handles chats drawn inside the page
  record_mac.py   records a manual run in Comet or Edge on macOS using a dedicated test profile
test_pages/   runbook page with every prompt, the E1-E4 test pages, markers.csv
analysis/     analysis scripts (generic marker search, per-assistant reports, E2 scoring)
results/      per-assistant results: answer transcripts, lab notes, screenshots, reports
```

See the [Windows setup guide](SETUP_GUIDE.md) and the [macOS recording instructions](TODO.md#how-to-do-an-assistant-what-you-can-reuse).
See [CONTRIBUTIONS.md](CONTRIBUTIONS.md) for individual contributions and [TODO.md](TODO.md) for project status.

## Results so far

Copilot in Edge is done; see [results/copilot/RESULTS.md](results/copilot/RESULTS.md).
Merlin is done; see [results/merlin/RESULTS.md](results/merlin/RESULTS.md).
Sider is done; see [results/sider/RESULTS.md](results/sider/RESULTS.md).
Perplexity in Comet is done. See [results/perplexity/RESULTS.md](results/perplexity/RESULTS.md).
Monica is done (free plan: it could not read pages): [results/monica/RESULTS.md](results/monica/RESULTS.md).
MaxAI is done (one run each): [results/maxai/RESULTS.md](results/maxai/RESULTS.md).

## Not in this repository

Raw traffic recordings (`.flow`) are kept off GitHub on purpose: they contain the test accounts' login tokens and our
network details. 
