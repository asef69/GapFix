# Question Quality Report

Owner: Dibya · Date: 2026-12-16 · Code: `backend/app/questions/`

Bad or too-easy questions would make every gap meaningless (`docs/PITCH.md` section 10), so this report records how the question engine was checked, what was found, and what was fixed.

## 1. How questions are made

Every question comes from a **template** that picks the answer first and builds the problem from it. SymPy computes the stored answer from the finished equation, independently of how the parameters were chosen. An LLM is never involved in questions, answers or scoring.

Before a question is shown it must pass:

- **Exact answer.** Rational numbers only, denominators ≤ 100, magnitude ≤ 10,000.
- **Independent check.** The answer is substituted back into the original equation. For quadratics, the number of roots must also match the discriminant.
- **Unambiguous.** No repeated root unless the template is meant to produce one; exactly one positive answer in word problems.
- **Round trip.** The stored answer, typed back in by a student, is marked correct.
- **Fresh.** The question's fingerprint (template + parameters) and its answer are both new for this student and topic, across every earlier session.

PROVE IT and retests use **different templates** from warm-up and practice (a different surface form, not just different numbers).

## 2. Automated checks

| Check | Result |
|---|---|
| Every template, 1,000 seeds: valid, exact answer, substitution check, round trip, worked steps present | 32 / 32 templates pass (32,000 questions) |
| Edge cases are actually generated: negative, zero, fraction answers; repeated roots only where intended; leading coefficient a = 1 and a ≠ 1 | All pass |
| 20 PROVE IT questions in a row for one student and topic: no repeated question or answer | All 5 topics pass |
| One student, 8 checks on one topic (40 questions): always fresh, never runs out | All 5 topics pass |
| PROVE IT shares no template, question or answer with warm-up/practice; retest shares none with PROVE IT | All 5 topics pass |
| Answer checker: 24 equivalent forms accepted, 8 wrong answers rejected, 22 malformed or malicious inputs rejected with a friendly message | All pass |

Run them with `uv run pytest tests/measure` (270 tests, about 3 minutes).

## 3. Templates (measured over 1,000 seeds each)

"Distinct answers" matters because a student never gets the same answer twice for a topic.

| Concept | Template | Used in | Diff. | Type | Distinct questions | Distinct answers | Negative | Fraction | Zero |
|---|---|---|---|---|---|---|---|---|---|
| completing_square | cs_number_to_add | warm-up / practice | 1 | number | 48 | 24 | 0% | 49% | 0% |
| completing_square | cs_solve_moved | practice | 2 | root_set | 80 | 80 | 76% | 0% | 0% |
| completing_square | cs_find_k_square_form | PROVE IT / retest | 1 | number | 383 | 79 | 13% | 0% | 1% |
| completing_square | cs_vertex_form_k | PROVE IT / retest | 1 | number | 395 | 79 | 82% | 0% | 2% |
| completing_square | cs_solve_leading_coefficient | PROVE IT / retest | 2 | root_set | 144 | 48 | 72% | 0% | 0% |
| completing_square | cs_solve_standard | PROVE IT / retest | 2 | root_set | 80 | 80 | 76% | 0% | 0% |
| completing_square | cs_word_garden | PROVE IT / retest | 3 | number | 198 | 33 | 0% | 0% | 0% |
| factoring | fa_monic | warm-up / practice | 1 | root_set | 153 | 153 | 77% | 0% | 0% |
| factoring | fa_nonmonic | practice | 2 | root_set | 524 | 362 | 78% | 82% | 0% |
| factoring | fa_moved_terms | PROVE IT / retest | 1 | root_set | 152 | 152 | 80% | 0% | 0% |
| factoring | fa_special_forms | PROVE IT / retest | 1 | root_set | 53 | 53 | 67% | 0% | 32% |
| factoring | fa_nonmonic_reordered | PROVE IT / retest | 2 | root_set | 578 | 360 | 78% | 81% | 0% |
| factoring | fa_product_form | PROVE IT / retest | 2 | root_set | 152 | 152 | 76% | 0% | 0% |
| linear_equations | le_two_step | warm-up / practice | 1 | number | 977 | 40 | 50% | 0% | 0% |
| linear_equations | le_both_sides | practice | 2 | number | 998 | 41 | 49% | 0% | 2% |
| linear_equations | le_fraction_coefficient | PROVE IT / retest | 1 | number | 830 | 70 | 48% | 0% | 0% |
| linear_equations | le_rearranged | PROVE IT / retest | 1 | number | 983 | 40 | 49% | 0% | 0% |
| linear_equations | le_brackets_both_sides | PROVE IT / retest | 2 | number | 999 | 41 | 49% | 0% | 3% |
| linear_equations | le_two_fractions | PROVE IT / retest | 2 | number | 932 | 41 | 48% | 0% | 3% |
| quadratic_formula | qf_discriminant_value | warm-up / practice | 1 | number | 881 | 185 | 32% | 0% | 1% |
| quadratic_formula | qf_solve_standard | practice | 2 | root_set | 582 | 397 | 75% | 57% | 0% |
| quadratic_formula | qf_count_solutions | PROVE IT / retest | 1 | number | 698 | 3 | 0% | 0% | 23% |
| quadratic_formula | qf_solve_monic | PROVE IT / retest | 1 | root_set | 207 | 207 | 73% | 0% | 10% |
| quadratic_formula | qf_negative_leading | PROVE IT / retest | 2 | root_set | 598 | 405 | 76% | 60% | 0% |
| quadratic_formula | qf_solve_rearranged | PROVE IT / retest | 2 | root_set | 516 | 363 | 75% | 84% | 0% |
| quadratic_formula | qf_word_rectangle | PROVE IT / retest | 3 | number | 564 | 29 | 0% | 0% | 0% |
| systems_of_equations | se_sum_difference | warm-up / practice | 1 | pair | 326 | 326 | 74% | 0% | 5% |
| systems_of_equations | se_general_small | practice | 2 | pair | 1000 | 341 | 71% | 0% | 12% |
| systems_of_equations | se_opposite_coefficients | PROVE IT / retest | 1 | pair | 997 | 344 | 72% | 0% | 9% |
| systems_of_equations | se_substitution_form | PROVE IT / retest | 1 | pair | 999 | 617 | 74% | 0% | 7% |
| systems_of_equations | se_general_large | PROVE IT / retest | 2 | pair | 1000 | 338 | 74% | 0% | 9% |
| systems_of_equations | se_rearranged | PROVE IT / retest | 2 | pair | 1000 | 345 | 72% | 0% | 9% |

Each topic has 2 templates for warm-up/practice and 4–5 for PROVE IT/retest, with at least two templates at difficulty 1 and at difficulty 2. The two demo gap topics (quadratic formula, completing the square) each have a difficulty-3 word problem.

## 4. Hand review

- 160 questions (5 per template) with answers, plus 96 with full worked solutions (3 per template), were read by hand.
- Every answer was correct; a sample was re-derived by hand (e.g. discriminant of −4x² − 2x − 9 = 0 is −140; the garden with a 12 m strip and area 85 m² has side 5 m).
- No question was wrong or degenerate. Some difficulty-1 questions are on the easy side but valid for their level, for example `x² = 25` (special form) and `−2x + 1 = 3x + 1` (answer 0).
- A formatting scan of 50 questions per template (prompts and steps) found no remaining display glitches.

## 5. Issues found and fixed

| Issue | How it was found | Fix |
|---|---|---|
| Completing-the-square templates sometimes picked a zero root, giving a constant of 0 (an equation better solved by factoring) | 1,000-seed test | Generators exclude zero roots |
| "What number completes the square?" had only 24 possible questions | Variety test (≥ 40 distinct per 200 seeds) | Coefficient range doubled → 48 |
| Worked steps showed `1x`, `-1x`, `+ -6y`, `(x + 8)(x)`, `+ 0`, `6(x)` | Hand review + formatting scan | Shared formatters for coefficients, signed terms and factors |
| A variable named `coef` shadowed the formatter of the same name in one template | 1,000-seed test (crash) | Renamed the variable |
| Word problems had only 11–13 possible answers and some linear templates 21, so a student repeating checks on one topic could run out of fresh answers after about 11 checks | Statistics in section 3 | Ranges widened (word problems 29–33 answers, linear 41) and an 8-check regression test added |
| 8 lint findings (imports, one missing `from None`) | Asef's `ruff` run | Fixed; `ruff check .` clean |

## 6. Known limits

- **Transfer gaps are rare.** With 5 questions per topic, missing only the difficulty-3 question still scores 80% (Cleared), so a "transfer" gap needs at least one other miss, which then classifies as a concept or procedure gap first. The classification is stated plainly in the UI and never more precise than the data supports.
- **Finite pools.** Fresh-answer pools are large but finite. The tests guarantee 8 checks per topic per student; much heavier use would eventually return a clear "couldn't prepare fresh questions" error rather than repeating a question.
- **Scope.** Algebra only, answers as numbers, solution sets or (x, y) pairs. Irrational roots are only used where the answer is a count of solutions.
- These are product checks of the question generator, not psychometric validation of difficulty.
