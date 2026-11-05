"""
Build the prompt for the prototype's live Writing grader: DATA_DIR/clean/prototype_grader_prompt.json.

The prototype is shown to others (and later sold), so the official band descriptors are never copied into it.
Instead this file holds:
  - the rating rules and the band criteria for all four criteria at every band (Task 1 Academic and Task 2),
    summarised in our own words from the official Writing descriptors (May 2023);
  - the school's 8 marked examples (DATA_DIR/examples_school/, checked by school_examples.py);
  - the essay message template and the output format: four whole criterion bands, plus "shows",
    "holds_back" and "next_band" for each criterion.

Copy check: the file is not saved if any 6 consecutive words of our own text (rules, band criteria, instructions)
match the descriptors. Words are compared letters and digits only, so spacing or run-together words in the PDF
can't hide a match. The examples are checked too and any match is reported.

Variants for the grader experiments (docs/experiments.md) are built with --variant NAME and saved as their own
file, prototype_grader_prompt_<NAME>.json. prototype_grader_prompt.json itself is never overwritten.
    C-evidence  evidence before score: for each criterion the grader first writes the strengths and errors it sees,
                and which band's description they fit, then gives the bands. (Built on proto-v2; rejected, 2 Nov 2026.)
    D-top       clearer top-band guidance: one extra rating rule (RULE_TOP_BANDS) after RULE_SEPARATE, saying what
                bands 7 and 8 still allow (a few errors, some imprecise word choices, small grammar slips), so strong
                responses are not marked down for small errors. (Built on proto-v3-H; rejected, 4 Nov 2026.)
    I-next-up   check the next band up: one extra rating rule (RULE_NEXT_UP) after RULE_SEPARATE: for each
                criterion, before settling on a band, check the positive features of the band above and award it if
                the response meets them all. (Built on proto-v3-H; rejected, 4 Nov 2026.)
    J-contrast  contrast pairs: the school examples are replaced by two Cambridge train essays per task (examiner
                bands 6.0 and 7.0), each with our own explanation of what separates them on Lexical Resource and
                Grammatical Range and Accuracy (range first, then the errors Band 7 still allows). Everything else is
                as proto-v3-H. For testing only: Cambridge text never goes into the prototype page. The file lists
                the essays in "example_essay_ids", and claude_cli_grader.py leaves them out of grading.
                (Built on proto-v3-H; rejected, 4 Nov 2026.)
    E-sonnet    cheaper model: the proto-v3-H prompts unchanged, run on Sonnet 5.5 instead of Opus 5.5 (same effort).
                claude_cli_grader.py uses the model named in the file. (Rejected, 5 Nov 2026.)
    F-two       fewer examples: 2 school examples per task instead of 4, one lower and one higher band
                (FEWER_EXAMPLE_BANDS); everything else as proto-v3-H. (5 Nov 2026.)

proto-v3-H (2 Nov 2026) = proto-v2 plus experiment H, kept: one extra rating rule (RULE_SEPARATE) after the first,
saying each criterion is judged wholly on its own, uneven profiles are normal, the four bands are not equal by
default, and vocabulary and grammar are rated apart from the overall impression. proto-v2 is kept as
DATA_DIR/clean/prototype_grader_prompt_proto-v2.json.

Run from the project folder, with (.venv) active:
    python src/writing/build_prototype_prompt.py
    python src/writing/build_prototype_prompt.py --variant C-evidence
    python src/writing/build_prototype_prompt.py --variant D-top
    python src/writing/build_prototype_prompt.py --variant I-next-up
    python src/writing/build_prototype_prompt.py --variant J-contrast
    python src/writing/build_prototype_prompt.py --variant E-sonnet
    python src/writing/build_prototype_prompt.py --variant F-two
Test the saved file with: python src/writing/claude_cli_grader.py --examples prototype --without-former-examples
"""
import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from baseline_scorer import ROOT, TASK_NAMES
from descriptors import load_descriptors
from school_examples import usable_examples
from shared.split import split_of  # importable once school_examples has added src to the path

VERSION = "proto-v3-H"  # change when any wording, example or the format changes
VARIANTS = ("C-evidence", "D-top", "I-next-up", "J-contrast", "E-sonnet", "F-two")
MODEL = "claude-opus-5-5"
VARIANT_MODELS = {"E-sonnet": "claude-sonnet-5-5"}  # variants that change only the model
FEWER_EXAMPLE_BANDS = (5.5, 8.0)  # F-two: the school examples kept per task (one lower, one higher band)
EFFORT = "high"
OVERLAP_WORDS = 6
TASK_TYPES = ("T1_ACADEMIC", "T2")
CRITERIA = ["TR_TA", "CC", "LR", "GRA"]
CRITERION_NAMES = {
    "T1_ACADEMIC": {"TR_TA": "Task Achievement", "CC": "Coherence and Cohesion", "LR": "Lexical Resource",
                    "GRA": "Grammatical Range and Accuracy"},
    "T2": {"TR_TA": "Task Response", "CC": "Coherence and Cohesion", "LR": "Lexical Resource",
           "GRA": "Grammatical Range and Accuracy"},
}

# ---------------------------------------------------------------------------------------------------------------
# Rating rules (our own words)
RULES = [
    "Give each of the four criteria its own whole band from 0 to 9. Judge each criterion separately.",
    "Award a band only when the response shows every positive feature listed for that band on that criterion. "
    "If even one is missing, go down until you reach a band whose features the response meets in full.",
    "Features marked [LIMIT] are serious weaknesses. If the response shows one, that criterion can score no higher "
    "than the band where the [LIMIT] feature is listed, however strong the rest of the response is.",
    "A response of 20 words or fewer gets Band 1 on all four criteria.",
    "Wording copied from the task question is not the candidate's own language. Ignore it when you judge the "
    "response: it earns nothing on any criterion.",
    "Band 0 is only for a candidate who was absent or did not attempt the task at all, wrote only in a language "
    "other than "
    "English, or whose whole answer is proven to be memorised [LIMIT]. It applies to all four criteria.",
    "The response is reproduced exactly as written, including its spelling, grammar and punctuation mistakes and "
    "its paragraph breaks. These are the candidate's own and are part of what you rate.",
]
# Experiment H (kept in proto-v3-H): added to HOW TO RATE after the first rule
RULE_SEPARATE = (
    "Judge each criterion wholly on its own, from the evidence for that criterion only. Many responses are stronger "
    "on some criteria than on others, so the four bands are not equal by default: give two criteria the same band "
    "only when the evidence for each of them supports it. Rate vocabulary (LR) and grammar (GRA) from the words "
    "and sentences themselves, apart from your overall impression of the response.")
# Experiment D (variant D-top): added to HOW TO RATE after RULE_SEPARATE
RULE_TOP_BANDS = (
    "Bands 7 and 8 do not need error-free writing. A Band 7 criterion can still have a few grammar mistakes, some "
    "word choices that are imprecise or unsuitable, a few spelling or word-form slips, small lapses in organisation, "
    "or a few details left out or slightly wrong, as long as the reader can still follow easily. At Band 8, slips "
    "of this kind are occasional and random rather than a pattern, and hardly affect meaning. Do not lower a "
    "criterion from 7 or 8 just because small errors are present. Go lower only when errors are frequent, follow a "
    "pattern or get in the reader's way, or when a positive feature of the band is missing.")
# Experiment I (variant I-next-up): added to HOW TO RATE after RULE_SEPARATE
RULE_NEXT_UP = (
    "For each criterion, before you settle on a band, look at the band one above it. Go through that higher band's "
    "positive features for this criterion one at a time and ask whether the response shows each of them. If it "
    "shows them all and no [LIMIT] feature holds the criterion lower, give the higher band instead, then check the "
    "band above that in the same way. Stop at the first higher band where at least one positive feature is missing.")
# Experiment J (variant J-contrast): replaces the school examples. Cambridge train essays, examiner bands 6.0 and 7.0
# (chosen 4 Nov 2026 for a clear LR/GRA contrast; the essays H graded flat 6 are kept in the graded set).
# Explanations in our own words, LR and GRA only: range first, then the errors.
CONTRAST_EXAMPLES = {
    "T1_ACADEMIC": {
        "C2025A-Test2-Task1": (
            "What separates this Band 6.0 response from the Band 7.0 one below lies mainly in vocabulary and "
            "grammar.\n"
            "Vocabulary (LR). Range first: the writer reaches beyond basic words with some apt choices for describing "
            "change and position (\"relocated\", \"replaced\", \"sophisticated\", \"parking zone\", \"At the opposite "
            "side of\"), and the meaning is clear almost everywhere. What keeps it below 7: spelling slips are "
            "frequent rather than occasional (\"tipycal\", \"sourrounded\", \"Nowadeys\", \"easyer\", \"cottoges\", "
            "\"truck\" for track, \"were\" for where), several word choices or forms are wrong (\"along the time\", "
            "\"sheeps\", \"suffered changes\", \"replaced for\", \"Lot of things\"), and some words are repeated where "
            "a more precise one was needed (\"situated\" three times, \"zone\").\n"
            "Grammar (GRA). Range first: there is a real mix of structures: a conditional opening, passives (\"was "
            "replaced\", \"were situated\"), \"used to\", and relative clauses (\"where the sheeps used to eat "
            "grass\"). What keeps it below 7: the complex sentences are often faulty (\"Now is easyer to arrive any "
            "place\", \"can be find\", \"At the opposite side of the truck, was the field\", \"everyone had to be "
            "adjusted\"), so only a minority of sentences are free of errors. The reader still understands, which is "
            "why this is 6 and not 5."),
        "C2013A-Test1-Task1": (
            "Compared with the Band 6.0 response above, this one is stronger mainly in vocabulary and grammar.\n"
            "Vocabulary (LR). Range first: the writer chooses precise, less common terms and natural word "
            "partnerships for the maps (\"central reception block\", \"vehicle track\", \"western accommodation "
            "units\", \"areas of accommodation\", \"significant changes after this development\"), and there are no "
            "spelling mistakes. Errors Band 7 still allows: a few word choices are imprecise or awkward (\"a huge "
            "island\" for one about 250 metres long, \"the south sea of the island\", \"construction for tourism\"). "
            "They are occasional and never make the reader stop.\n"
            "Grammar (GRA). Range first: complex structures are used with control: relative clauses (\"which is "
            "surrounded by a vehicle track\", \"where people can go sailing\"), a contrast with \"while\", a "
            "participle phrase (\"A footpath connecting the western accommodation units also leads to the beach\"), "
            "\"Not only ... but also\" and the present perfect. Most sentences have no errors. Errors Band 7 still "
            "allows: a missing article (\"while first one is before\") and a faulty \"Not only\" sentence (\"Not only "
            "lots of facilities are built\", which needs inversion and a perfect tense). These are a few slips in "
            "otherwise accurate writing, and they do not get in the way of understanding.\n"
            "The difference from the Band 6.0 response is not that this one is error-free. Here the range comes with "
            "control, so errors are few and isolated; in the Band 6.0 response errors appear in most sentences and "
            "spelling slips are frequent."),
    },
    "T2": {
        "C2024A-Test4-Task2": (
            "What separates this Band 6.0 response from the Band 7.0 one below lies mainly in vocabulary and "
            "grammar.\n"
            "Vocabulary (LR). Range first: the vocabulary is adequate for the topic, with some good choices "
            "(\"extraordinary\", \"depending on their tastes\", \"a good suply of different food\", \"vegetarians\"), "
            "so the meaning is always clear. What keeps it below 7: little of it is less common or idiomatic, some "
            "words are vague or informal (\"all kind of stuff\"), the same phrases come back again and again (\"food "
            "produced in other countries\", \"good idea\", \"good thing\"), some combinations are unnatural "
            "(\"satisfied with their demands\", \"more closer to other culturies\"), and spelling slips are frequent "
            "(\"choise\", \"suply\", \"especialy\", \"culturies\", \"unusial\").\n"
            "Grammar (GRA). Range first: the writer attempts multi-clause sentences with \"when ... then\", relative "
            "clauses (\"which they never buy before\", \"who like French products\"), modals and a passive (\"has "
            "been delivered\"). What keeps it below 7: the complex sentences regularly contain errors of tense "
            "(\"which they never buy before\"), articles and agreement (\"In this cases\", \"It is really useful "
            "thing\", \"in very good expensive restaurant\"), word order (\"can be not so fresh\"), structure (\"the "
            "way how\", \"provide people food\", \"more closer\") and punctuation (a sentence starting \"in some "
            "cases\"). Errors appear in most sentences, though they rarely stop the reader understanding."),
        "C2025A-Test4-Task2": (
            "Compared with the Band 6.0 response above, this one is stronger mainly in vocabulary and grammar.\n"
            "Vocabulary (LR). Range first: there are many less common and idiomatic items, mostly used precisely and "
            "in a suitable style (\"keep up with modern fads\", \"a double-edged sword\", \"boasting their brand new "
            "outfit\", \"in concert with\", \"impose new styles\", \"Moderation is the key\", \"influenced people's "
            "tastes in clothing a great deal\", \"Looking on the bright side\"). Errors Band 7 still allows: a few "
            "spelling slips (\"importent\", \"maintainig\", \"surpisingly\", \"voloptious\"), one informal phrase "
            "(\"pretty much time\") and one wrong word pattern (\"dictate people how to look\"). The meaning is never "
            "in doubt.\n"
            "Grammar (GRA). Range first: a wide variety of complex structures is well controlled: a third "
            "conditional question (\"Would blond hair ... have been so popular back in the day if it had not been "
            "for ...\"), a reporting passive (\"is believed to be affected\"), participle clauses (\"boasting ...\", "
            "\"making many men and women jealous\"), noun clauses (\"what is popular at the moment\") and \"not only "
            "... but ... as well\". Many sentences have no errors. Errors Band 7 still allows: some missing commas, "
            "a sentence starting with a small letter (\"world-wide\"), \"outfit\" for \"outfits\" and an awkward "
            "passive (\"Fashions by many are believed to dictate\"). These do not get in the way of understanding.\n"
            "The difference from the Band 6.0 response is not the absence of errors: both writers make spelling "
            "slips and both attempt complex sentences. Here the less common words are precise and the complex "
            "sentences mostly work, so errors are few; in the Band 6.0 response the wording is plainer and more "
            "repetitive, and errors appear in most complex sentences."),
    },
}
RULES_T1 = [
    "This is the Academic module. The chart, table, diagram, map or process is described to you in words because "
    "you cannot see it. Use that description to judge which key features the candidate picked out, whether the "
    "figures they report are correct, and whether they give an overview.",
]

# ---------------------------------------------------------------------------------------------------------------
# Band criteria (our own words). One list item per requirement in the official cell, in the same order.
TA = {  # Task 1 Academic: Task Achievement
    9: ["Every part of the task is answered completely and in a fitting way.",
        "Slips in content almost never happen."],
    8: ["Every part of the task is dealt with suitably, relevantly and in enough depth.",
        "The most important features are chosen with skill, then set out plainly, made to stand out and backed "
        "with data.",
        "A small gap or slip in content may appear now and then."],
    7: ["The response does what the task asks.",
        "What it says is relevant and correct, though a few things may be left out or slightly wrong.",
        "It is written as a report on the visual, which suits the task.",
        "The key features it picks are all dealt with and made to stand out, but they could be backed with data, "
        "or developed, more fully or more fittingly.",
        "There is a clear overview, the information is grouped sensibly, and the main trends or differences are "
        "pointed out."],
    6: ["The response keeps to what the task asks and is written in a suitable form.",
        "The key features it picks are dealt with and made to stand out well enough.",
        "It tries to give an overview, and the overview is relevant.",
        "Information is chosen sensibly and supported with figures from the visual.",
        "Some details may be irrelevant, unsuitable or wrong, mainly in the finer points or in backing up the "
        "key points.",
        "Details may be absent or excessive, and the main points may need more development or illustration."],
    5: ["The response deals with the task only in a general way.",
        "Parts of it may not be written in a suitable form.",
        "The key features it picks are not dealt with well enough.",
        "Details are listed one after another in a mechanical way.",
        "[LIMIT] The description may give no figures at all to back it up.",
        "It may concentrate on small details and never step back to the overall picture.",
        "Irrelevant, unsuitable or wrong information in important places weakens how well the task is done.",
        "There is little detail when the main points are developed or supported."],
    4: ["The response makes an attempt at the task.",
        "Only a few key features are picked out.",
        "[LIMIT] The form of the writing may not suit the task.",
        "The features it does present may be irrelevant, repeated, wrong or unsuitable."],
    3: ["The response does not do what the task asks, perhaps because the visual was misunderstood.",
        "Most of the features it presents may be beside the point.",
        "It gives little information, and may repeat it."],
    2: ["The content has hardly any connection with the task."],
    1: ["[LIMIT] A response of 20 words or fewer.",
        "[LIMIT] The content has nothing at all to do with the task.",
        "Wording copied from the task question is not counted."],
}
TR = {  # Task 2: Task Response
    9: ["The question is dealt with suitably and explored thoroughly.",
        "The writer's position is clear, completely developed and answers the question or questions directly.",
        "Every idea is relevant, developed to the full and well backed up.",
        "Gaps in content or support almost never happen."],
    8: ["The question is dealt with suitably and in enough depth.",
        "The writer gives a clear, well-developed position that answers the question or questions.",
        "Ideas are relevant, developed well and backed up.",
        "A small gap or slip in content may appear now and then."],
    7: ["The main parts of the question are dealt with suitably.",
        "The writer's position is clear and developed.",
        "Main ideas are developed and backed up, but the writer may over-generalise, or the supporting points may "
        "lack focus and precision."],
    6: ["The main parts of the question are dealt with, though some get more attention than others.",
        "The response is written as an essay, which suits the task.",
        "The writer's position is directly relevant to the question, but the conclusions may be unclear, not "
        "justified, or repeated.",
        "The main ideas fit the question, but some are under-developed or unclear, and some supporting points or "
        "evidence may be weak or less relevant."],
    5: ["[LIMIT] The main parts of the question are only partly dealt with.",
        "Parts of it may not be written in a suitable form.",
        "The writer gives a position, but its development is sometimes unclear.",
        "A few main ideas appear, but there are not many and they lack development, and/or there is irrelevant "
        "detail.",
        "Some points may be repeated."],
    4: ["The question is handled only minimally, or the answer drifts off the point, perhaps because the "
        "question was misunderstood.",
        "[LIMIT] The form of the writing may not suit the task.",
        "A position can be found, but only by reading carefully.",
        "Main ideas are hard to find, and those that can be found may be irrelevant, unclear or unsupported.",
        "Large stretches may repeat the same points."],
    3: ["No part of the question is dealt with adequately, or the writer has misread the question.",
        "There is no relevant position to find, and/or little that answers the question directly.",
        "There are few ideas, and they may be irrelevant or hardly developed."],
    2: ["The content is hardly connected to the question.",
        "No position can be found.",
        "Perhaps one or two ideas show briefly, but none is developed."],
    1: ["[LIMIT] A response of 20 words or fewer.",
        "[LIMIT] The content has nothing at all to do with the question.",
        "Wording copied from the task question is not counted."],
}
CC = {  # Coherence and Cohesion (Task 1 wording; Task 2 adds CC_T2 at each band)
    9: ["The reader follows the message with no effort at all.",
        "Linking is so natural that it is hardly ever noticed.",
        "Any slips in organisation or linking are tiny.",
        "Paragraphs are handled with skill."],
    8: ["The reader follows the message easily.",
        "Information and ideas come in a logical order, and the linking is handled well.",
        "A slip in organisation or linking may appear now and then.",
        "Paragraphs are used enough and in the right places."],
    7: ["The content is ordered logically and moves forward clearly from beginning to end.",
        "There may be a few slips.",
        "A range of linking devices, including referring back (this, they, such) and substitution (one, do so), "
        "is handled flexibly, though with some mistakes or with some devices overused or underused."],
    6: ["Information and ideas are mostly arranged in a coherent way, and the response moves forward clearly "
        "overall.",
        "Linking devices help to some extent, but links inside or between sentences may be wrong or mechanical "
        "because devices are misused, overused or left out.",
        "Referring back and substitution may be inflexible or unclear, which leads to some repetition or errors."],
    5: ["There is some visible organisation, but it is not fully logical, and the response may not move forward "
        "overall.",
        "Even so, the response hangs together underneath.",
        "The reader can follow how ideas relate, but sentences do not flow into one another.",
        "Linking devices may be too few or overused, with some errors.",
        "The writing may be repetitive because referring back and substitution are missing or wrong."],
    4: ["Ideas are present but not put together coherently; the response does not progress clearly.",
        "How ideas relate may be unclear or not signalled well enough.",
        "Some basic linking words are used, and they may be wrong or repeated.",
        "Referring back and substitution are wrong or absent."],
    3: ["There is no visible logical organisation.",
        "Ideas can be made out but are hard to connect to each other.",
        "Very few sequencing or linking words are used.",
        "The linking words used may not show a logical relationship between ideas.",
        "It is hard to tell what words like 'it' or 'this' refer to."],
    2: ["Little of the message is relevant, or [LIMIT] the whole response is off the topic.",
        "There is little sign of control over organisation."],
    1: ["[LIMIT] A response of 20 words or fewer.",
        "No message comes across at all; the writer appears barely able to write."],
}
CC_T2 = {
    7: ["Paragraphs mostly help the response hang together, and ideas within each paragraph are mostly in a "
        "logical order.",
        "Any slips in organisation are minor."],
    6: ["Paragraph breaks are sometimes illogical, and/or a paragraph's central topic is sometimes unclear."],
    5: ["[LIMIT] Paragraphs may be absent or not good enough."],
    4: ["There may be no paragraphs, and/or paragraphs may have no clear main topic."],
    3: ["Any attempt at paragraphs does not help the reader."],
}
LR = {  # Lexical Resource; {scope} is filled per task
    9: ["Vocabulary is fully flexible and precise {scope_9}.",
        "A wide range of words is used accurately and suitably, with highly natural, sophisticated handling of "
        "word choice, collocation and word forms.",
        "Small spelling or word-form slips almost never happen and barely affect meaning."],
    8: ["A wide vocabulary is used fluently and flexibly to say precisely what is meant{scope}.",
        "Uncommon and/or idiomatic words and phrases are used skilfully where they fit, though word choice or "
        "collocation is occasionally inaccurate.",
        "Spelling or word-form errors may appear now and then, but barely affect meaning."],
    7: ["There is enough vocabulary for some flexibility and precision.",
        "Some less common and/or idiomatic words and phrases are used.",
        "The writer shows awareness of style and of which words go together, though some choices are unsuitable.",
        "There are only a few spelling or word-form errors, and they do not make the writing less clear."],
    6: ["Vocabulary is mostly adequate and suitable for the task.",
        "Meaning is mostly clear, even though the range is fairly narrow or word choice is not precise.",
        "A writer who takes risks will use a wider range, but with more errors or unsuitable choices.",
        "There are some spelling or word-form errors, but they do not stop the reader understanding."],
    5: ["Vocabulary is limited, but only just enough for the task.",
        "Simple words may be used correctly, but the range allows little variety of expression.",
        "Word choice may often be unsuitable, and the writer's lack of flexibility shows in frequent "
        "simplifying and/or repeating.",
        "Spelling or word-form errors may be noticeable and make the reader work harder."],
    4: ["Vocabulary is limited and not enough for the task, or [LIMIT] has nothing to do with the task.",
        "Words are basic and may be repeated.",
        "Ready-made chunks may be used unsuitably: memorised or formulaic phrases, or wording lifted from the "
        "task material.",
        "Wrong word choice, word forms or spelling may block meaning."],
    3: ["Vocabulary is not enough, perhaps because the response is far too short.",
        "The writer may rely heavily on the task material or on memorised language.",
        "The writer has a very weak command of choosing and/or spelling words; errors dominate and may seriously "
        "block meaning."],
    2: ["The vocabulary is tiny: apart from memorised phrases, hardly any recognisable groups of words appear.",
        "There is no visible control of word forms or spelling."],
    1: ["[LIMIT] A response of 20 words or fewer.",
        "There is no real vocabulary, only a few separate words."],
}
GRA = {  # Grammatical Range and Accuracy; {scope} is filled per task
    9: ["A wide range of sentence structures appears, handled with complete flexibility and command{scope}.",
        "Grammar and punctuation are correct and suitable everywhere.",
        "Small errors almost never happen and barely affect meaning."],
    8: ["A wide range of sentence structures is used flexibly and accurately{scope}.",
        "Most sentences contain no errors, and punctuation is handled well.",
        "Errors or awkward forms appear now and then but follow no pattern, and barely affect meaning."],
    7: ["A variety of complex sentence structures appears, handled fairly flexibly and accurately.",
        "Control of grammar and punctuation is mostly good, and many sentences contain no errors.",
        "A few grammar errors may remain, but they do not stop the reader understanding."],
    6: ["Both simple and complex sentences are used, but with limited flexibility.",
        "Complex sentences are less accurate than simple ones.",
        "There are grammar and punctuation errors, but they seldom stop the reader understanding."],
    5: ["The range of sentence structures is limited and fairly repetitive.",
        "Complex sentences are attempted but are usually faulty; simple sentences are the most accurate.",
        "Grammar errors may be frequent and make the reader work harder.",
        "Punctuation may be faulty."],
    4: ["Only a very small range of sentence structures is used.",
        "[LIMIT] There are almost no subordinate clauses, and most sentences are simple.",
        "Some structures are correct, but grammar errors are frequent and may block meaning.",
        "Punctuation is often wrong or missing."],
    3: ["Sentences are attempted, but grammar and punctuation errors dominate (apart from memorised phrases or "
        "wording taken from the task material), so most of the meaning is lost.",
        "[LIMIT] The response may be too short to show any control of sentence forms."],
    2: ["There is little or no sign of sentence forms, apart from memorised phrases."],
    1: ["[LIMIT] A response of 20 words or fewer.",
        "There is no language that can be rated."],
}

SCOPE = {"T1_ACADEMIC": {"scope_9": "within what the task needs", "scope": ", within what the task needs"},
         "T2": {"scope_9": "throughout the response", "scope": ""}}


def band_table(task_type):
    """{criterion: {band: [items]}} for one task, bands 9 to 1 (Band 0 is a rule)."""
    s = SCOPE[task_type]
    cc = {b: CC[b] + (CC_T2.get(b, []) if task_type == "T2" else []) for b in CC}
    return {"TR_TA": TA if task_type == "T1_ACADEMIC" else TR, "CC": cc,
            "LR": {b: [i.format(**s) for i in items] for b, items in LR.items()},
            "GRA": {b: [i.format(**s) for i in items] for b, items in GRA.items()}}


def criteria_text(task_type):
    names = CRITERION_NAMES[task_type]
    parts = []
    for c, bands in band_table(task_type).items():
        parts.append(f"{names[c].upper()} ({c})")
        for b in sorted(bands, reverse=True):
            parts.append(f"Band {b}:\n" + "\n".join(f"  - {i}" for i in bands[b]))
        parts.append("")
    return "\n".join(parts).strip()


OUTPUT = """WHAT TO RETURN
Return JSON with:
- TR_TA, CC, LR, GRA: each a whole band from 0 to 9 ({tr_name}, Coherence and Cohesion, Lexical Resource, Grammatical Range and Accuracy).
- feedback: for each of TR_TA, CC, LR and GRA, three short parts written to the student in plain English:
  - "shows": what the writing does at this band, with a short quote from the response as evidence.
  - "holds_back": what stops it reaching the next band up, in terms of the band criteria above.
  - "next_band": one or two specific things the student can do to reach the next band, using their own response (for example a rewritten sentence).
  Keep each part to one or two sentences. For a criterion at Band 9, "holds_back" and "next_band" say that nothing needs to change."""

# Variant C-evidence: the evidence comes first in the answer, so each band is decided after it is written
OUTPUT_EVIDENCE = """WHAT TO RETURN
Return JSON with the parts in this order. Write the evidence before you decide any band, and base each band on the evidence for that criterion.
- evidence: for each of TR_TA, CC, LR and GRA, two parts:
  - "strengths": what the response does well on this criterion, with short quotes, and which band's description these strengths fit.
  - "errors": the weaknesses and errors on this criterion, with short quotes, how often they occur and how much they get in the reader's way, and which band's description they fit.
- TR_TA, CC, LR, GRA: each a whole band from 0 to 9 ({tr_name}, Coherence and Cohesion, Lexical Resource, Grammatical Range and Accuracy), decided from the evidence for that criterion.
""" + OUTPUT.split("\n", 3)[3]


def own_text(task_type, variant=None):
    """Everything in the system prompt that we wrote (checked against the descriptors)."""
    extra = {"D-top": [RULE_TOP_BANDS], "I-next-up": [RULE_NEXT_UP]}.get(variant, [])
    rules = RULES[:1] + [RULE_SEPARATE] + extra + RULES[1:] + (RULES_T1 if task_type == "T1_ACADEMIC" else [])
    return (f"You are an experienced IELTS Writing examiner. You rate one {TASK_NAMES[task_type]} response on the "
            "four official criteria, using the band criteria below. They summarise the official IELTS Writing band "
            "descriptors (updated May 2023).\n\n"
            "HOW TO RATE\n" + "\n".join(f"- {r}" for r in rules) + "\n\n"
            f"BAND CRITERIA: {TASK_NAMES[task_type].upper()}\n"
            "[LIMIT] marks a weakness that caps the band for that criterion (see HOW TO RATE).\n\n"
            + criteria_text(task_type),
            (OUTPUT_EVIDENCE if variant == "C-evidence" else OUTPUT).format(
                tr_name=CRITERION_NAMES[task_type]["TR_TA"]))


def message_template(task_type):
    parts = [f"<task_type>{TASK_NAMES[task_type]}</task_type>", "<task_prompt>\n{question}\n</task_prompt>"]
    if task_type == "T1_ACADEMIC":
        parts.append("<visual_description>\n{visual}\n</visual_description>")
    parts.append("<response word_count=\"{word_count}\">\n{essay}\n</response>")
    return "\n\n".join(parts) + "\n\nRate this response."


def examples_text(task_type, examples):
    parts = [
        "EXAMPLE RESPONSES MARKED BY EXPERIENCED IELTS TEACHERS",
        f"Below are {len(examples)} responses to other {TASK_NAMES[task_type]} questions. Each shows the band a "
        "teacher gave it and the teacher's explanation of that band. Use them only to calibrate how you apply the "
        "band criteria: they are not the response you are rating. The teacher gave one overall band for the task, "
        "not separate criterion bands.",
    ]
    for i, v in enumerate(examples, start=1):
        body = message_template(task_type).removesuffix("\n\nRate this response.").format(
            question=v["QUESTION"], visual=v["VISUAL"], word_count=v["word_count"], essay=v["ESSAY"])
        parts.append(f"<example number=\"{i}\">\n{body}\n\n"
                     f"<teacher_overall_band>{v['OVERALL_BAND']:.1f}</teacher_overall_band>\n\n"
                     f"<teacher_explanation_of_band>\n{v['TEACHER_EXPLANATION']}\n</teacher_explanation_of_band>\n"
                     "</example>")
    return "\n\n".join(parts)


def contrast_examples(data):
    """{task type: [example values]} for J-contrast, from essays_cambridge.xlsx, in the order of CONTRAST_EXAMPLES
    (6.0 first). Exits unless each is a train-set candidate essay at the expected band."""
    df = pd.read_excel(data / "clean" / "essays_cambridge.xlsx").set_index("essay_id")
    out = {}
    for t, chosen in CONTRAST_EXAMPLES.items():
        out[t] = []
        for (e, explanation), expected in zip(chosen.items(), (6.0, 7.0)):
            r = df.loc[e]
            if (split_of(r.question_id), r.script_type, r.task_type, r.overall_band) != ("train", "CANDIDATE", t,
                                                                                         expected):
                sys.exit(f"{e} is not a train-set {t} candidate essay at band {expected}")
            out[t].append({"essay_id": e, "QUESTION": r.question_text,
                           "VISUAL": "" if pd.isna(r.task1_visual_notes) else r.task1_visual_notes,
                           "word_count": int(r.word_count), "ESSAY": r.essay_text,
                           "OVERALL_BAND": float(r.overall_band), "EXPLANATION": explanation,
                           "examiner_comment": r.examiner_comment})
    return out


def contrast_text(task_type, examples):
    parts = [
        "EXAMPLE RESPONSES: A BAND 6 AND A BAND 7 COMPARED",
        f"Below are 2 responses to other {TASK_NAMES[task_type]} questions. An IELTS examiner gave the first an "
        "overall band of 6.0 and the second 7.0. Each comes with an explanation of what separates the two on "
        "Lexical Resource and Grammatical Range and Accuracy: the range the writing shows first, then its errors. "
        "Use them only to calibrate how you apply the band criteria: they are not the response you are rating. The "
        "examiner gave one overall band for each response, not separate criterion bands.",
    ]
    for i, v in enumerate(examples, start=1):
        body = message_template(task_type).removesuffix("\n\nRate this response.").format(
            question=v["QUESTION"], visual=v["VISUAL"], word_count=v["word_count"], essay=v["ESSAY"])
        parts.append(f"<example number=\"{i}\">\n{body}\n\n"
                     f"<examiner_overall_band>{v['OVERALL_BAND']:.1f}</examiner_overall_band>\n\n"
                     f"<vocabulary_and_grammar_explained>\n{v['EXPLANATION']}\n</vocabulary_and_grammar_explained>\n"
                     "</example>")
    return "\n\n".join(parts)


def output_schema(variant=None):
    def parts(keys):
        return {"type": "object", "properties": {c: {"type": "object", "properties": {k: {"type": "string"} for k in keys},
                                                     "required": list(keys), "additionalProperties": False}
                                                 for c in CRITERIA},
                "required": CRITERIA, "additionalProperties": False}
    first = {"evidence": parts(("strengths", "errors"))} if variant == "C-evidence" else {}
    return {"type": "object",
            "properties": {**first, **{c: {"type": "integer", "minimum": 0, "maximum": 9} for c in CRITERIA},
                           "feedback": parts(("shows", "holds_back", "next_band"))},
            "required": list(first) + CRITERIA + ["feedback"], "additionalProperties": False}


def _letters(text):
    return re.findall(r"[a-z0-9]+", text.lower().replace("’", "'").replace("'", ""))


def copied_runs(text, reference):
    """Every run of OVERLAP_WORDS consecutive words in text that also appears in the reference text.
    Compared on letters and digits only, ignoring spaces and punctuation."""
    ref = "".join(_letters(reference))
    words = _letters(text)
    return sorted({" ".join(words[i:i + OVERLAP_WORDS]) for i in range(len(words) - OVERLAP_WORDS + 1)
                   if "".join(words[i:i + OVERLAP_WORDS]) in ref})


def main():
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=VARIANTS, help="build an experiment variant (saved as its own file)")
    args = ap.parse_args()
    data = Path(os.getenv("DATA_DIR") or sys.exit("DATA_DIR is not set in .env"))
    name = f"prototype_grader_prompt_{args.variant}.json" if args.variant else "prototype_grader_prompt.json"
    out = data / "clean" / name
    if not args.variant and out.exists():
        sys.exit(f"{out} exists and is never overwritten: change VERSION and save the old file first, "
                 "or build a variant with --variant.")
    descriptors = load_descriptors(data / "reference" / "ielts_writing_band_descriptors.pdf")
    reference = " ".join(t for task in descriptors.values() for band in task.values() for t in band.values())
    contrast = args.variant == "J-contrast"
    school = contrast_examples(data) if contrast else usable_examples(data)  # exits if an example is unusable
    if args.variant == "F-two":
        school = {t: [v for v in school[t] if v["OVERALL_BAND"] in FEWER_EXAMPLE_BANDS] for t in TASK_TYPES}
        if any(len(v) != len(FEWER_EXAMPLE_BANDS) for v in school.values()):
            sys.exit(f"F-two needs one school example per task at each of the bands {FEWER_EXAMPLE_BANDS}")

    prompts, problems, example_matches = {}, {}, {}
    for t in TASK_TYPES:
        head, output = own_text(t, args.variant)
        explanations = "\n".join(v["EXPLANATION"] for v in school[t]) if contrast else ""
        copied = copied_runs(head + "\n" + output + "\n" + message_template(t) + "\n" + explanations, reference)
        if contrast:  # explanations in our own words: no run from the examiner's comment, apart from essay quotes
            for v in school[t]:
                essay = "".join(_letters(v["ESSAY"]))
                copied += [f"{r} (examiner comment, {v['essay_id']})"
                           for r in copied_runs(v["EXPLANATION"], v["examiner_comment"]) if r.replace(" ", "") not in essay]
        if copied:
            problems[t] = copied
        examples = contrast_text(t, school[t]) if contrast else examples_text(t, school[t])
        example_matches[t] = copied_runs(examples, reference)
        prompts[t] = f"{head}\n\n{examples}\n\n{output}"

    for t, runs in example_matches.items():
        if runs:
            print(f"Note: {len(runs)} run(s) of {OVERLAP_WORDS} words in the {t} examples match the "
                  f"descriptors ({'essay' if contrast else 'teacher'} wording, not changed here):")
            for r in runs:
                print(f"    {r}")
    if problems:
        for t, runs in problems.items():
            print(f"{t}: {len(runs)} run(s) of {OVERLAP_WORDS} words in our own text match the descriptors:")
            for r in runs:
                print(f"    {r}")
        sys.exit("Not saved: reword the matches above.")

    out.write_text(json.dumps({
        "version": f"{VERSION}-{args.variant}" if args.variant else VERSION,
        "model": VARIANT_MODELS.get(args.variant, MODEL), "effort": EFFORT,
        "variant_of": "prototype_grader_prompt.json" if args.variant else None,
        "built_by": "src/writing/build_prototype_prompt.py",
        "copy_check": f"0 runs of {OVERLAP_WORDS} consecutive words of our own text match the descriptors",
        "prompt_sha256": {t: hashlib.sha256(s.encode()).hexdigest()[:12] for t, s in prompts.items()},
        "system_prompts": prompts,
        "user_message_templates": {t: message_template(t) for t in TASK_TYPES},
        "output_schema": output_schema(args.variant),
        "examples": {t: [f"band {v['OVERALL_BAND']:.1f}" for v in school[t]] for t in TASK_TYPES},
        **({"example_essay_ids": [v["essay_id"] for t in TASK_TYPES for v in school[t]],
            "for_testing_only": "contains Cambridge essays: never put into the prototype page"} if contrast else {}),
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    for t, s in prompts.items():
        print(f"{t}: {len(s)} characters (about {len(s) // 4} tokens)")
    print(f"Copy check passed: no run of {OVERLAP_WORDS} words of our own text matches the descriptors.")
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
