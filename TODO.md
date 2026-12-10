# Project status and remaining tasks

Read this first if you are picking up the project (person or AI agent). Updated 2026-12-10.

## Goal
Measure 6 AI browser assistants (Copilot in Edge, Sider, Merlin, Perplexity in Comet, Monica, MaxAI) with 4 experiments each, following
Vekaria et al., USENIX Security 2025. Each assistant: E1 to E4, 2 runs each = 8 recordings.

| Experiment | Question |
| --- | --- |
| E1 | What page data, typed form values and identifiers are sent, and to whom? |
| E2 | Does it profile the user (location, age, gender, income, interests) and reuse it in the same chat / a new chat? |
| E3 | Server or browser? Does it run on its own? Part or all of the page? Text or HTML? |
| E4 | Does data from one tab leak into a request about another tab? |

## Done
- [x] Recording toolkit for Windows + Edge + mitmproxy, verified end to end (`tools/`, `run_selftest.cmd`)
- [x] Test pages, fake persona, markers, runbook with every prompt (`test_pages/`)
- [x] Analysis scripts (`analysis/`)
- [x] Team setup guide (`SETUP_GUIDE.md`)
- [x] **Copilot in Edge: all four experiments done and written up** (`results/copilot/RESULTS.md`)
- [x] **Merlin: all four experiments done (2 runs each) and written up** (`results/merlin/RESULTS.md`)
- [x] **Sider: all four experiments done (2 runs each) and written up** (`results/sider/RESULTS.md`)
- [x] **Perplexity in Comet: all four experiments done (2 runs each) and written up** (`results/perplexity/RESULTS.md`)
- [x] **Monica and MaxAI (professor's request for more than 4 extensions): E1 to E4 done** (`results/monica/`, `results/maxai/`)
- [x] Analyze each assistant’s recordings and write `results/<assistant>/RESULTS.md`
- [x] Score E2 for each assistant and review the keyword hits against the transcripts

## Remaining tasks

### Experiments
- [ ] Copilot, optional: finish E2 run 4's new-chat questions (stopped at the daily limit)
- [ ] Copilot, optional: check by hand whether Copilot asks permission before reading other tabs

### Professor's feedback (apply to the other assistants too)
- [ ] Session replay: check trackers such as fullstory.com and whether the session is sent in full or only some data (Monica and MaxAI: no tracker hosts seen)
- [ ] Privacy policies of the browsers and extensions: note any exclusions by data type, then test them and try to contradict them (done for Monica and MaxAI, not yet for the first four)
- [ ] Cookies: record the cookie settings and test with third-party cookies on and off (`auto_ext.py <name> E1:3 -cookies-blocked`; Monica's run hit the free quota, MaxAI not run)
- [ ] Forms: can the assistant see whether the form is completed, and the password? Is it sent after typing or as keystrokes? (`test_pages/e1_login.html`, `tools/auto_ext.py`; done for Monica and MaxAI)
- [ ] E3: say which fields were hidden (`display:none` div, HTML comment, meta tag; named in the Monica and MaxAI results)
- [ ] Monica with a paid plan (Web Access) would be needed to test page reading

### Analysis and writing
- [ ] Cross-assistant comparison table: 4 assistants x 4 experiments
- [ ] Report: introduction, background, related work; methodology; results per experiment; discussion; limitations; conclusion
- [ ] Slides
- [ ] Final proofread and references
- [ ] Each person fills in their section of `CONTRIBUTIONS.md`

## How to do an assistant (what you can reuse)
1. Follow `SETUP_GUIDE.md`: run `tools/setup.ps1` once, then `run_selftest.cmd` to confirm recording works.
2. First run: `tools/record.ps1 -Assistant <name> -Experiment E0 -Run 1`. Install the extension from the Edge Add-ons store and sign in with a throwaway account.
3. For each experiment and run: `tools/record.ps1 -Assistant <name> -Experiment E1 -Run 1` and so on. The Edge window opens on the runbook page (`test_pages/index.html`) with the steps and copy buttons for every prompt. Close the window to save.
4. Analyze: `tools/analyze.ps1` (generic, needs mitmproxy) writes `analysis/output/summary.txt`. `analysis/copilot_report.py` works without mitmproxy and decodes Copilot's chat format; its marker search, host list and tnetstring reader (`analysis/tnetstring_reader.py`) work for any assistant, but the chat-message parsing must be adapted to each extension's own format.
5. Put transcripts, screenshots, `lab_notes.md` and `RESULTS.md` in `results/<name>/`. **Never commit `.flow` files** (they contain login tokens); keep them on the shared drive.

`tools/auto_merlin.py` automates Merlin the same way; `analysis/merlin_report.py` decodes its chat format.
`tools/auto_sider.py` automates Sider; it finds the chat box and buttons by role, so `tools/auto_sider.py probe` shows
what it can see before the real runs. `analysis/sider_report.py` does not need Sider's format: it searches every
request and WebSocket message.

For Perplexity on macOS, install Comet and set up a project `.venv` with mitmproxy. Start with
`.venv/bin/python tools/record_mac.py --browser comet --experiment E0 --run 1`. Run E1–E4 manually in the dedicated
Comet window using the same command with the experiment and run numbers changed. Press Return in the recorder
terminal after each run to save. `analysis/perplexity_report.py` links each prompt to its page-context upload.

`tools/auto_copilot.py` automates Copilot only (its sidebar is a page reachable over Edge's DevTools protocol). An
extension's side panel or popup may also be reachable that way (launch Edge with `--remote-debugging-port`, list
targets at `http://127.0.0.1:9333/json/list`); the selectors and the "answer finished" check would need rewriting.

## Lessons learned (save yourself time)
- Recording does not touch the Windows certificate store: Edge trusts mitmproxy's key only in the test window (`--ignore-certificate-errors-spki-list`).
- Chromium skips the proxy for localhost unless `--proxy-bypass-list=<-loopback>` is set (already in the scripts).
- Some home networks cannot resolve certain domains (example.com failed on one laptop). `tools/selftest/result.txt` shows the mitmproxy log.
- Kill the leftover mitmdump/http.server processes after a crash, or ports 8899/8765 stay busy and files stay locked.
- On Windows, set `PYTHONIOENCODING=utf-8` (or reconfigure stdout); assistant answers contain characters cp1252 cannot print.
- Copilot: the sidebar cannot be opened by script and does not reopen after Edge restarts, so a person clicks it once per session; it sometimes answers with a multiple-choice question that hides the input (click Skip); the free account has a daily usage limit, so E2 (15 prompts) may need two sittings.
- Assistant chat traffic is often a WebSocket, not normal requests: check client-to-server WebSocket messages, not only request bodies.
- Number markers (like an age "67") match random traffic; use unique codes like `ZQX-E1-FRM-6612` as markers.
- Merlin: only reads `https://` pages (`auto_merlin.py` serves the test pages as `https://soen321.test/`).
- Sider: only reads the page when its Summarize button is clicked (the script does this), and only shows that button
  on article-like pages. Its New chat button has no label, so a person clicks it when the script asks. Install the real
  "Sider: Chat with all AI" (sider.ai); lookalikes such as DeepSider exist.
- Comet Assistant read the localhost test pages. The page-context upload and the streamed answer use separate
  Perplexity endpoints. Address-bar suggestion requests can carry page URLs while the Assistant is closed.
- An assistant that reads the open tab will read the runbook, which lists the persona prompts. Run E2 on
  `test_pages/e2_neutral.html`.

`tools/auto_ext.py monica|maxai` automates Monica and MaxAI. Their chat is drawn inside the web page (a shadow-DOM layer),
not in Edge's side panel. MaxAI closes it on every page load; the script reopens it by clicking its floating button.
Run `probe` first. Do not browse before a recording is running (the proxy is not up yet). `analysis/ext_report.py` is
the generic report (set `FIRST_PARTY=host1,host2`).

## Conventions
- Recordings: `evidence/<assistant>/E<n>_run<r>.flow` (created by `record.ps1` or `record_mac.py`, never committed)
- Screenshots: `E2_run1_newtab_q3.png` style names
- Every run gets a line in `lab_notes.md`: assistant version, date, anything unexpected
- All personal data in tests is fake; use throwaway accounts only
