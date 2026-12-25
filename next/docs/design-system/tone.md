---
url: https://clawbio.ai/docs/design-system/tone.md
description: "How ClawBio sounds on the site, in the docs and in pull requests, with five rules, examples and the required disclaimer."
---

# Tone

How ClawBio sounds on the site, in the docs and in pull requests.

## Who we write for

Three readers, often at once. Write so the least technical one can follow and the most technical one is not slowed down.

| Reader                                                                                                                           | What they want                                                                 |
| -------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| ![Pixel drawing of a researcher](/docs/assets/design-system/who-researcher.webp){width=69 height=69} Researchers                 | Will run a skill on their own data. They want the method, inputs and outputs.  |
| ![Pixel drawing of a developer](/docs/assets/design-system/who-developer.webp){width=69 height=69} Contributors and their agents | Will open a pull request. They want exact steps and the checks that must pass. |
| ![Pixel drawing of a clinician](/docs/assets/design-system/who-clinician.webp){width=69 height=69} Clinicians with no code       | Want to know what it does and whether to trust it. Write so they can follow.   |

## Five rules

1. **Say what it does, then why it matters.** Lead with the verb and the object. Specifics carry the confidence.
2. **Show the evidence, with date and scope.** A number never stands alone. If it is partial or stale, say so in the same sentence.
3. **Be honest about limits.** ClawBio is a trust layer. Name what does not work yet. Never imply clinical use.
4. **Plain words, exact terms.** Use real names (CPIC, ClinVar, PLINK2) so experts can search, and plain outcomes so everyone follows.
5. **Calm, not hyped.** No "revolutionary", "seamless", "unlock" or "supercharge". No exclamation marks.

## Write this, not that

| Write                                                                             | Not                                                       |
| --------------------------------------------------------------------------------- | --------------------------------------------------------- |
| Calculate polygenic risk scores from consumer genetic data using the PGS Catalog. | A powerful, cutting-edge solution for polygenic insights. |
| 161 of 182 tests passing, as of 26 Jul 2026, across 10 skills.                    | 88.5% accuracy!                                           |
| Exact files vary by skill, and some replays still need local tools.               | Fully reproducible, every time.                           |
| Your genome is analysed on your machine.                                          | Enterprise-grade, privacy-first data handling.            |
| No skills match your search. Check the spelling or browse by domain.              | Oops! Something went wrong.                               |

## Mechanics

| What     | How                                                                                                |
| -------- | -------------------------------------------------------------------------------------------------- |
| Spelling | British: analyse, personalised, summarise, colour, licence, catalogue                              |
| Case     | Sentence case for headings, buttons and labels. Names keep their casing: ClawBio, ClinVar, nf-core |
| Dashes   | No em dashes in new copy. Use a colon, comma, full stop or brackets                                |
| Numbers  | Digits for counts. Dates as 26 Jul 2026. Live counts come from the build, never typed              |
| Person   | "You" for the reader, in the active voice. "We" only for the ClawBio project                       |
| Code     | Backticks inline, and one runnable command per line in blocks                                      |
| Links    | Say where they go: "Read the contribution guide", not "Click here"                                 |
| Health   | "Risk score", "association", "may affect". Never "diagnosis", "you have" or "you will"             |

## Required disclaimer

Any page that shows results or describes a skill close to clinical use carries this, word for word.

> ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical decisions.
