---
name: frontend-ux
description: Build GapFix's student verification journey and accessible EdTech interface. Use for onboarding, assessment, gap map, remediation, retest, and progress UI.
---

# Frontend / UX Skill

## Objective
Make the learning-verification loop visually obvious and trustworthy.

## Required Journey
Landing → material upload → topic selection → warm-up → practice (optional guarded helper) → PROVE IT → result/confidence gap → gap map → source-grounded fix → retest → improvement.

## Visual Priorities
The screen hierarchy should emphasize:
1. independent performance
2. confidence versus actual performance
3. specific concept gaps
4. exact learning source
5. improvement after retest

## UX Language
Prefer:
- "This concept needs reinforcement."
- "Your independent score was..."
- "Here's the source passage relevant to this gap."
- "You felt 90% sure, you got 50% right." (confidence gap as feedback)
- "Cleared" for concepts at or above 80%; "strong on X, Y needs work" for gap summaries

Avoid shame-oriented language.

## Accessibility
- keyboard navigation
- sufficient contrast
- responsive layouts
- clear focus states
- text labels for status
- do not rely on color alone

## Interaction Rules
The student must clearly understand when they are in independent/closed-book mode.
The PROVE IT action must be visually prominent.
Confidence must be captured before answer submission where product logic requires it.
The fix screen shows the passage with document/chapter/section/page (P0) and, as P1, the real uploaded PDF page opened at that page.
The practice helper (P1) is a hint panel, not a chat: hint + page reference first, "Show worked solution" enabled only after an attempt, source passage always visible.

## Done Criteria
A judge can complete the entire loop without developer intervention, and every state has clear loading/error/empty states.
