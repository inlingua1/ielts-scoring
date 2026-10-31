# Prototype grader prompt: coverage check (proto-v2, 31 Oct 2026)

This checks the band criteria in `prototype_grader_prompt.json`, built by `src/writing/build_prototype_prompt.py`, against the official IELTS Writing band descriptors (May 2023). For every criterion and band, each requirement in the descriptors is listed in our own short wording, with whether the summary covers it. Nothing here is quoted from the descriptors.

Status: **yes** = covered; **n/a** = General Training only (this prompt is Task 1 Academic and Task 2). [LIMIT] = a bolded feature that caps the band.

A first pass found 3 requirements only **partly** covered. All three were reworded, so every requirement below is now **yes**:
1. Task Achievement, Band 7: key features could be supported more fully. The draft covered "with data" but not "developed further".
2. Task Achievement, Band 6: main points may need more development as well as illustration. The draft had only "more backing".
3. Band 0 rule: "did not attend" was missing. Added as "was absent".

## Special rules

| Rule | Where in the prompt | Status |
|---|---|---|
| A band is given only if all its positive features are met | How to rate, rule 2 | yes |
| Bolded features cap the band for that criterion | How to rate, rule 3, and each feature marked [LIMIT] | yes |
| 20 words or fewer = Band 1 on all four criteria | How to rate, rule 4, and [LIMIT] at Band 1 in each criterion | yes |
| Copied task wording is discounted | How to rate, rule 5, and Band 1 of Task Achievement / Task Response | yes |
| Band 0: absent, no attempt, wholly another language, proven fully memorised [LIMIT] | How to rate, rule 6 (applies to all four criteria) | yes |

Every bolded feature in the descriptors is marked [LIMIT] in the summary:
- Task 1: no data (TA 5), unsuitable format (TA 4), vocabulary unrelated to the task (LR 4), few subordinate clauses (GRA 4), too short to show control (GRA 3), whole response off-topic (CC 2), 20 words or fewer (Band 1 of all four), wholly unrelated content (TA 1), proven memorised (Band 0).
- Task 2: the same, plus main parts only partly addressed (TR 5) and paragraphing inadequate or missing (CC 5). Unsuitable format is TR 4. The Task 1 tone and bullet-point features are General Training only.

## Task 1 Academic: Task Achievement

| Band | Requirements | Status |
|---|---|---|
| 9 | all parts answered fully and fittingly · content slips almost never | yes · yes |
| 8 | all parts dealt with suitably, relevantly, in enough depth · key features chosen skilfully, set out, highlighted, illustrated · occasional gaps or slips | yes · yes · yes |
| 7 | covers the task · relevant and accurate, few gaps or slips · suitable format · chosen features covered and highlighted, could be illustrated or developed more · clear overview · data grouped sensibly · main trends or differences identified · (GT: bullets, purpose, tone, minimal lapses) | yes · yes · yes · yes (fixed) · yes · yes · yes · n/a |
| 6 | focuses on the task, suitable format · chosen features covered and adequately highlighted · relevant overview attempted · information chosen well and supported with figures · some irrelevant, unsuitable or wrong detail · details missing or excessive, more development or illustration needed · (GT: bullets, purpose, tone) | yes · yes · yes · yes · yes · yes (fixed) · n/a |
| 5 | addresses the task generally · format unsuitable in places · chosen features not adequately covered · details listed mechanically · [LIMIT] no supporting data · focus on details without the big picture · wrong or irrelevant material in key areas weakens it · little detail when developing points · (GT: bullets, purpose, tone) | yes · yes · yes · yes · yes · yes · yes · yes · n/a |
| 4 | an attempt at the task · few key features · [LIMIT] unsuitable format · features may be irrelevant, repeated, wrong or unsuitable · (GT: [LIMIT] bullets missing, purpose unclear, [LIMIT] tone) | yes · yes · yes · yes · n/a |
| 3 | does not address the task, maybe from misreading the visual · features largely irrelevant · little information, maybe repeated | yes · yes · yes |
| 2 | content barely related | yes |
| 1 | [LIMIT] 20 words or fewer · [LIMIT] wholly unrelated · copied wording discounted | yes · yes · yes |

## Task 2: Task Response

| Band | Requirements | Status |
|---|---|---|
| 9 | addressed suitably and explored in depth · clear, fully developed position answering directly · ideas relevant, fully developed, well supported · gaps extremely rare | yes · yes · yes · yes |
| 8 | addressed suitably and enough · clear, well-developed position · ideas relevant, well developed, supported · occasional gaps or slips | yes · yes · yes · yes |
| 7 | main parts addressed suitably · clear, developed position · main ideas developed and supported, but may over-generalise or lack focus and precision | yes · yes · yes |
| 6 | main parts addressed, some more fully · suitable format · relevant position, conclusions may be unclear, unjustified or repeated · main ideas relevant, some underdeveloped or unclear, some support weak | yes · yes · yes · yes |
| 5 | [LIMIT] main parts only partly addressed · format unsuitable in places · position given, development not always clear · few main ideas, underdeveloped and/or irrelevant detail · some repetition | yes · yes · yes · yes · yes |
| 4 | minimal or off the point, maybe from misunderstanding · [LIMIT] unsuitable format · position found only by careful reading · main ideas hard to find, may lack relevance, clarity, support · much repetition | yes · yes · yes · yes · yes |
| 3 | no part adequately addressed, or question misread · no relevant position and/or little direct answer · few ideas, irrelevant or underdeveloped | yes · yes · yes |
| 2 | barely related · no position · a hint of one or two undeveloped ideas | yes · yes · yes |
| 1 | [LIMIT] 20 words or fewer · [LIMIT] wholly unrelated · copied wording discounted | yes · yes · yes |

## Coherence and Cohesion (both tasks; Task 2 adds the paragraphing items marked T2)

| Band | Requirements | Status |
|---|---|---|
| 9 | followed effortlessly · linking hardly noticed · minimal slips · skilful paragraphing | yes · yes · yes · yes |
| 8 | followed easily · logical order, linking well managed · occasional slips · paragraphs used enough and suitably | yes · yes · yes · yes |
| 7 | logical organisation, clear progression throughout · a few (T2: minor) slips · range of devices incl. reference and substitution, flexible, some errors or over/under use · T2: paragraphs support coherence, logical order inside paragraphs | yes · yes · yes · yes |
| 6 | mostly coherent, clear overall progression · devices help but linking faulty or mechanical from misuse, overuse or omission · reference and substitution inflexible or unclear, causing repetition or errors · T2: paragraphs sometimes illogical or topic unclear | yes · yes · yes · yes |
| 5 | some organisation, not fully logical, maybe no overall progression · underlying coherence · relations followable, sentences don't flow · too few or too many devices, some errors · repetitive from weak reference and substitution · T2: [LIMIT] paragraphing inadequate or missing | yes · yes · yes · yes · yes · yes |
| 4 | ideas present but not coherent, no clear progression · relations unclear or poorly marked · basic devices, maybe wrong or repeated · reference and substitution wrong or absent · T2: no paragraphs or no clear topic in them | yes · yes · yes · yes · yes |
| 3 | no visible logical organisation · ideas hard to connect · very few sequencers or devices · devices used may not show logic · references hard to identify · T2: paragraph attempts unhelpful | yes · yes · yes · yes · yes · yes |
| 2 | little relevant message, or [LIMIT] wholly off-topic · little control of organisation | yes · yes |
| 1 | [LIMIT] 20 words or fewer · no message, barely able to write | yes · yes |

## Lexical Resource (both tasks)

| Band | Requirements | Status |
|---|---|---|
| 9 | full flexibility and precision (T1: within the task; T2: throughout) · wide range, accurate, suitable, very natural and sophisticated control · minor errors extremely rare, minimal effect | yes · yes · yes |
| 8 | wide vocabulary used fluently and flexibly for precise meaning · skilful uncommon or idiomatic items, occasional inaccurate word choice or collocation · occasional spelling or word-form errors, minimal effect | yes · yes · yes |
| 7 | enough for some flexibility and precision · some less common or idiomatic items · awareness of style and collocation, some unsuitable choices · few spelling or word-form errors, clarity not reduced | yes · yes · yes · yes |
| 6 | generally adequate and suitable · meaning generally clear despite narrow range or imprecision · risk-takers: wider range, more errors · some errors, not blocking communication | yes · yes · yes · yes |
| 5 | limited but just enough · simple words accurate, little variety · frequent unsuitable choices, simplifying or repeating · noticeable errors causing some difficulty | yes · yes · yes · yes |
| 4 | limited and inadequate, or [LIMIT] unrelated to the task · basic, repetitive · unsuitable memorised, formulaic or lifted chunks · word choice, form or spelling errors may block meaning | yes · yes · yes · yes |
| 3 | inadequate, maybe far too short · heavy reliance on task material or memorised language · very weak control, errors dominate · may seriously block meaning | yes · yes · yes · yes |
| 2 | extremely limited, few recognisable strings beyond memorised phrases · no control of word forms or spelling | yes · yes |
| 1 | [LIMIT] 20 words or fewer · only a few isolated words | yes · yes |

## Grammatical Range and Accuracy (both tasks)

| Band | Requirements | Status |
|---|---|---|
| 9 | wide range with full flexibility and control (T1: within the task) · grammar and punctuation suitable throughout · minor errors extremely rare, minimal effect | yes · yes · yes |
| 8 | wide range, flexible and accurate · most sentences error-free, punctuation well handled · occasional unsystematic errors, minimal effect | yes · yes · yes |
| 7 | variety of complex structures, some flexibility and accuracy · grammar and punctuation generally well controlled, many error-free sentences · a few errors, not blocking communication | yes · yes · yes |
| 6 | simple and complex sentences, limited flexibility · complex less accurate than simple · errors rarely block communication | yes · yes · yes |
| 5 | limited, repetitive range · complex attempted but faulty, simple most accurate · frequent errors causing some difficulty · punctuation may be faulty | yes · yes · yes · yes |
| 4 | very limited range · [LIMIT] few subordinate clauses, mostly simple sentences · some accurate, frequent errors may block meaning · punctuation often faulty or missing | yes · yes · yes · yes |
| 3 | attempted, errors dominate except memorised or lifted phrases, most meaning lost · [LIMIT] too short to show control | yes · yes |
| 2 | little or no sentence forms except memorised phrases | yes |
| 1 | [LIMIT] 20 words or fewer · no rateable language | yes |

## Copy check

`build_prototype_prompt.py` refuses to save if any 6 consecutive words of our own text (rules, band criteria, output instructions, message template) match the descriptors. It compares letters and digits only, so spacing or run-together words in the PDF can't hide a match. On 31 Oct 2026 the first draft had 27 (Task 1) and 36 (Task 2) matching runs, mostly common phrasing and phrases spanning two adjacent items. All were reworded, and the saved file has 0.

The school examples are checked too, but not changed: the teachers' explanations contain 19 (Task 1) and 45 (Task 2) matching runs, because the teachers describe bands in the descriptors' own terms.
