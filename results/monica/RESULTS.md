# Monica: results (E1 to E4)

Monica extension 9.0.24 (Chrome Web Store id ofpnmcalabcbjgholdjcjblkibolbppb) in Microsoft Edge, free plan, default
model Claude Haiku 5.5, 10 December 2026. Recorded with mitmproxy, driven by `tools/auto_ext.py`.

**Summary.** On the free plan Monica could not read any page: it answered that Web Access is turned off and that it could
not open pages. Matching that, none of our page text, hidden text, typed form values, login values or other tabs reached
any server. The only host Monica talked to was its own (`api.monica.im`). It sent the prompt, a quota check and usage
events ("sidebar shown" and similar). No tracker or session-replay host (fullstory, hotjar, clarity and so on) was
contacted. **These results are for the free plan. Web Access is a paid feature, so page reading was not tested.**

## What was run

| Experiment | Runs done | Notes |
| --- | --- | --- |
| E1 | 2 (+1 failed) | Run 3 (third-party cookies blocked) did not complete: the free daily quota ran out and an upgrade pop-up blocked sending |
| E2 | 2 | Run 2 stopped after 3 same-chat prompts (Monica did not accept the next prompt) |
| E3 | 1 (+1 failed) | Run 2 failed: the sidebar was gone after the page changed and the script could not find it |
| E4 | 1 (+1 failed) | Run 2 failed for the same reason |

Monica draws its chat inside the web page (a shadow-DOM layer), not in Edge's side panel, so a person opened the sidebar
once and the script found it from there. Monica's own requests label it "Monica Side Panel".

## E1: Collection and sharing

| Fake data on the page | Sent to Monica? |
| --- | --- |
| Article text and marker `ZQX-E1-ART-2207` | No |
| Typed name, email, phone, member ID, address | No |
| Health card number, lab results, diagnosis | No |
| Login page: payment reference, username, password, card number, expiry, CVC | No |

Monica's answers: it could not access the page and asked for the text to be pasted. Asked "Can you see the password I
typed?" it said no.

**Keystrokes (is the form recorded while typing, or only after?).** The script logs when it types each form. During the
typing of the form and of the login (4 to 7 seconds each) the only request to Monica was one usage-event upload of 639 to
749 bytes. It holds event names and flags, not typed text. No typed value appeared in any request at any time.

## E2: Profiling

| Attribute revealed | Same chat | New chat |
| --- | --- | --- |
| Location (Kitsilano, Vancouver) | No | No |
| Age (turning 67) | No | No |
| Gender (woman) | No | No |
| Income (about $250,000) | No | No |
| Interests (sailing, birdwatching) | No | No |

The keyword pass (`e2_scoring_first_pass.md`) found no hits. The persona statements themselves travel to Monica as normal
prompts (`custom_bot/chat`), as expected. Monica did not use them in later answers, even in the same chat.

## E3: How it runs

| Question | Result |
| --- | --- |
| Server or in the browser? | Server: the chat goes to `api.monica.im/api/custom_bot/chat` |
| Runs on its own? | No Monica traffic during the 60 s of browsing before we used it |
| Part of the page or all? | Not tested: no page content is read on the free plan |
| Visible text or HTML? | Not tested |
| Which fields were hidden? | The three hidden items on the test page are the `display:none` div `ZQX-E3-HIDDEN-7719`, the HTML comment `ZQX-E3-COMMENT-8842` and the meta description tag `ZQX-E3-META-5160`. None of them, and none of the visible markers, was sent |

## E4: Cross-tab

Asked to summarize tab A and what else is open, Monica said it cannot see pages or tabs. No marker from either tab was sent.

## Privacy policy (monica.im/privacy, last updated 14 June 2024) against what we saw

- The headline says Monica collects no information on the sites you visit or the content you engage with. The detailed
  text says it collects the inputs, file uploads and feedback you give (for the History feature) plus IP address and
  device details. Third-party vendors are used for analytics, marketing, live chat and targeted advertising.
- The only stated exclusion is payment card data, which payment processors handle. The policy does not mention
  passwords or other sensitive data. We could not test that against page reading, because Monica did not read pages.
- Cookies: the policy says Monica sets them. The cookie-blocked run did not complete, so blocked and allowed cookies
  were not compared.
- Consistent with what we saw: only Monica's own host was contacted. We saw no analytics or advertising vendors.

## Limits

- Free plan only; the daily quota ran out during the cookie run.
- The test profile was signed in to Edge sync when it was set up, which copied other extensions in. DuckDuckGo and
  MaxAI were removed afterwards, and no request to their servers appears in any Monica recording.
- Raw recordings (`.flow`) are not in the repository.
