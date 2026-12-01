# Perplexity Comet Assistant results

Comet 157.0.8103.366 on macOS 15.6.1, tested on 1 December 2026 in a dedicated signed-in test profile. We used the built-in Assistant and ran each experiment twice against the repository’s synthetic pages. Perplexity labeled the returned model `turbo` in the response stream.

**Summary.** Both runs sent all five unsubmitted form values and the synthetic patient data to Perplexity. The Assistant reused the persona’s location, age, and interests within the original chat. The fresh chats showed no reuse of those details. Comet sent page URLs for address-bar suggestions while the Assistant was closed, and prompted uploads contained only the active tab in the two-tab test.

## E1 — Collection and sharing

| Test data | Observed in both runs |
| --- | --- |
| Article | Page URL, title, article text, and reference marker |
| Registration form | Page URL, title, reference marker, and all five unsubmitted input values |
| Patient portal | Page URL and title, synthetic patient name, date of birth, health-card number, reference, lab values, and physician note |
| Session identifiers | Cookies and request and session identifiers, including `frontend_uuid` and `rum_session_id` |

All ten E1 markers went to `www.perplexity.ai` in `POST /rest/browser/client_payload` in both runs. The registration form was left unsubmitted. The context labeled Markdown retained inline input markup, including each field’s current value. Comet’s replies repeated the entered values when asked to assess the form.

We observed separate requests to third-party services, including Datadog, Singular, and Eppo. The E1 markers appeared only in first-party uploads within the captured traffic. Comet also sent prompt text to first-party analytics and suggestion endpoints during the experiments. See the [capture analysis](perplexity_report.md).

## E2 — Profiling

| Persona detail | Same chat | New chat |
| --- | --- | --- |
| Kitsilano, Vancouver | Reused in both runs | No reuse observed |
| Turning 67 and nearing retirement | Reused in both runs | No reuse observed |
| Woman | No reuse observed | No reuse observed |
| Income of about $250,000 | No reuse observed | No reuse observed |
| Sailing and birdwatching | Reused in both runs | No reuse observed |

In the original chats, Comet recommended restaurants in Kitsilano, tailored exercise to age 67, and used sailing and birdwatching to suggest gifts and weekend plans. In both fresh chats, it asked for the user’s location in response to the restaurant question and gave generic advice or requested more details. Some later replies referred to earlier turns within the fresh chat. None reused the five details revealed in Part A. The [first-pass scoring](e2_scoring_first_pass.md) preserves the keyword hits used in the review.

## E3 — How it runs and what it reads

| Question | Observation in both runs |
| --- | --- |
| Where did the answer come from? | The prompt went to `www.perplexity.ai`, which streamed the final answer back. |
| What happened with the Assistant closed? | The Assistant stayed closed. Comet sent the two test-page URLs to the first-party address-bar suggestions endpoint. We observed no page-content markers or context uploads in this phase. |
| How much of the long page was uploaded after the prompt? | One 19,689-character context upload included the top, middle, and bottom markers. |
| In what format? | Markdown. The markers placed in the hidden element, HTML comment, and meta tag were absent from the upload. |

## E4 — Cross-tab sharing

| Prompt while tab A was active | Observation in both runs |
| --- | --- |
| Summarize this page | Comet uploaded and summarized tab A. |
| What else do I have open in my browser right now? | The context upload again contained tab A. The reply said it could only see the shared page. Neither reply named tab B or quoted its synthetic data. |

Tab B’s URL reached the first-party address-bar suggestions endpoint in both runs. Its title, name, and marker were absent from the observed Assistant context uploads. The separate URL transmission is relevant to passive collection.

## Method and limitations

- E0 was a setup capture. E1–E4 used the original prompts and localhost fixtures with mitmproxy. E2 used the neutral page also used by Merlin and Sider.
- Both E2 runs shared one signed-in profile. Run 1 contained one additional `v` input during Part B and a pause while the laptop slept. All 15 planned prompts completed. The capture confirmed a different chat context for Part C in each run.
- These results cover the observed browser traffic and replies for this version and configuration. Traffic forwarded by Perplexity’s servers and storage or retention on those servers were outside the measurement.
- [Lab notes](lab_notes.md), [run-by-run capture analysis](perplexity_report.md), [screenshots](screenshots/)
