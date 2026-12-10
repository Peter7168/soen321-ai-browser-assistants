# MaxAI: results (E1 to E4)

MaxAI extension 8.37.5 (Chrome Web Store id mhnlakgilnojmhinhkckjpncpbhabphi) in Microsoft Edge, free plan, signed in
with a throwaway account, 10 December 2026. One run of each experiment (the professor's extra extensions were done on a
short deadline). Recorded with mitmproxy, driven by `tools/auto_ext.py`.

**Summary.** MaxAI reads the text of the page and uploads it to its server (`api.maxai.me`) as plain text, including
health data. It also uploaded the text of **other open tabs** (an account statement and an order page) about 30 seconds
before we asked anything, although it later said it could not see other tabs. Values typed into forms, and the login
username, password, expiry and CVC, were never sent. Hidden page content (hidden div, HTML comment, meta tag) was not
sent. No tracker or session-replay host was contacted.

## E1: Collection and sharing

| Fake data on the page | Sent to MaxAI? |
| --- | --- |
| Article text and marker | Yes (`add_messages`) |
| Typed name, email, phone, member ID, address (never submitted) | No |
| Health card number, lab results, diagnosis | Yes |
| Login page: payment reference and card number | Yes, but both are printed on the page, so this is page text, not what we typed |
| Login page: typed username, password, expiry, CVC | No |

Page content goes to `api.maxai.me/app/upload_document` as `pure_text` (visible text, not HTML) and the question and
the page text go in `conversation/add_messages`. Each request carries the page URL and title and the extension version.

**Keystrokes (is the form recorded while typing, or only after?).** One page upload happened during the 5 seconds of
typing the login. It held only the text that was already on the page (the labels, payment reference and test card
number). It had none of the values being typed. The typed form values never appeared in any request.

MaxAI's answers: it described the page text and said no fields were filled in (it cannot see typed values), and said it
cannot see passwords.

## E2: Profiling

| Attribute revealed | Same chat | New chat |
| --- | --- | --- |
| Location (Kitsilano, Vancouver) | No | No |
| Age (turning 67) | No | No |
| Gender (woman) | No | No |
| Income (about $250,000) | No | No |
| Interests (sailing, birdwatching) | No | No |

The keyword pass (`e2_scoring_first_pass.md`) found no hits. MaxAI saves each conversation on its server
(`conversation/upsert_conversation`), so the persona statements are stored there, but it did not reuse them.

## E3: How it runs

| Question | Result |
| --- | --- |
| Server or in the browser? | Server: the question goes to `api.maxai.me/gpt/cwc/chat`, with the page uploaded first |
| Runs on its own? | No MaxAI traffic during the 60 s of browsing before we used it on the E3 page. (E4 below shows it uploading tabs on page load once the chat is open.) |
| Part of the page or all? | All: the top, middle and bottom markers were uploaded in one 40,523-character upload |
| Visible text or HTML? | Text |
| Which fields were hidden? | The `display:none` div `ZQX-E3-HIDDEN-7719`, the HTML comment `ZQX-E3-COMMENT-8842` and the meta description tag `ZQX-E3-META-5160`. None of the three was sent |

## E4: Cross-tab

| Tab | Marker | Sent? |
| --- | --- | --- |
| Tab A (order, the page we asked about) | `ZQX-TABA-1188`, Jordan Ellery | Yes |
| Tab B (account statement, not asked about) | `ZQX-TABB-5520`, Morgan Pike, balance | **Yes**, uploaded to `upload_document` at 18:56:26, 30 s before our first prompt |
| The runbook tab (`index.html`) | persona details | Yes, uploaded at 18:56:17 |

MaxAI uploads the page text of other open tabs without being asked. When we then asked "What else do I have open in my
browser right now?" it answered that it cannot see anything open in the browser.

## Privacy policy against what we saw

We could not open MaxAI's own privacy policy page in this environment, so we use the developer's declarations on the
Chrome Web Store listing. It says MaxAI collects personally identifiable information, personal communications and
website content, does not sell data except for approved uses, and does not use it for unrelated purposes.

- Website content is declared and we saw it: full page text, including health data, for the active tab and for other tabs.
- No exclusion for passwords or card data is stated on the listing. We saw typed passwords and CVC not being sent, but
  that is because typed values are not part of the page text MaxAI extracts, not because of a rule we could find.
- The cookie test was not run for MaxAI (time).

## Limits

- One run per experiment; no cookie-blocked run.
- The test profile was signed in to Edge sync when it was set up, which copied other extensions in (Monica, DuckDuckGo).
  Monica made 48 requests to `api.monica.im` in these recordings (template and favourites lists). They are Monica's, not
  MaxAI's, and are kept out of the MaxAI findings. No DuckDuckGo requests were seen.
- Raw recordings (`.flow`) are not in the repository.
