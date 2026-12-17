# Pilot Evaluation (preliminary prototype study)

Owner: Dibya · Status: **not run yet**. The results table is filled in from real app data after the sessions.

This is a small classmate pilot of the GapFix prototype, reported as a **preliminary prototype study**: 5–8 people, no control group, no significance or causal claims (`docs/PITCH.md` decision D7).

## 1. Question

When students practise with help and then take a closed-book check on fresh questions:

1. How far apart are practice performance and independent performance?
2. How far apart are confidence and independent performance (the confidence gap)?
3. After studying the cited page from their own material, does a fresh retest score higher?

## 2. Protocol (about 20 minutes per person)

1. **Before the session.** Upload the demo textbook (the openly licensed OpenStax PDFs in `data/demo/`) on the pilot machine. Don't use participants' own files: on the free Gemini tier, prompts may be used by Google (`docs/TECH_DECISIONS.md`, Known Risks).
2. Give each participant a **fresh browser profile or private window**, so each gets a new anonymous student.
3. Participant chooses the topics the pilot covers (suggested: the quadratic formula and completing the square, plus linear equations).
4. **Practice.** Any help their course would allow, including AI tools.
5. **PROVE IT.** Closed-book: no notes, no AI, no textbook. Confidence is rated before each answer.
6. **Results and gap map.** Let them read the confidence-gap reveal themselves; don't explain it first.
7. **Fix.** For one gap, they open the fix screen and study the cited passage and page (about 5 minutes).
8. **Retest** that gap.
9. Optional, 2 minutes: ask "Was anything confusing?" and "Was the cited page the right page?" Write notes without names.

Do not record names, emails, student numbers or screenshots with personal data. The app stores only an anonymous random id.

## 3. Producing the results

After the sessions, on the pilot machine:

```powershell
cd backend
$env:PYTHONUTF8 = "1"   # the table contains "→"; without this, redirecting the output on Windows fails
uv run python scripts/pilot_report.py --since 2026-12-16
```

The script reads the stored attempts and prints a markdown table, one row per participant (P1, P2, …), using each person's first finished check. It excludes the demo student and prints medians. Paste the output into section 4 unchanged.

Columns: practice score and confidence; PROVE IT score and confidence; confidence gap (confidence − score, in points); number of gaps; gaps retested; mean PROVE IT score of the retested gaps → mean retest score; improvement in points.

## 4. Results

*Not run yet.*

## 5. Notes from participants

*Not run yet.*

## 6. Limits

- Very small, self-selected sample of classmates from one course; not representative.
- No control group, so a higher retest score can't be attributed to the fix screen alone (it is also a second attempt, and the participant knows the topic is a gap).
- Questions are generated per person, so participants answered different (equivalent) questions.
- Thresholds (80 / 60) are product heuristics, not validated cut-offs.
