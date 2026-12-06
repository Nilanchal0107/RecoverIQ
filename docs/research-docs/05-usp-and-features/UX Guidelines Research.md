---
type: research-note
status: researching
owner: AI
updated: 2026-12-06
tags: [ux, research]
---

# UX Guidelines Research

> **Status: researching (gathered by AI on 2026-12-06, pending team review).** This note holds the outside facts that [[Design System]], [[User Flows and Screen Inventory]] and [[Wireframes]] rely on beyond the requirement notes. Most sources were read through search-result text, not opened in full. Each finding says how far to trust it.

**Question:** what makes the agent app and the manager web app easier to use for our users: budget Android phones, outdoor work, Hindi and Marathi readers, weak signal, and borrowers who receive messages?

## Findings

1. **Touch targets on Android:** at least 48 × 48 dp, separated by 8 dp or more (about 9 mm). An icon may be drawn at 24 dp inside a 48 dp touch area [[Sources#^src-231|231]].
2. **Touch targets on the web:** WCAG 2.2 criterion 2.5.8 (level AA) sets a floor of 24 × 24 CSS px, with exceptions for spacing and inline links. The stricter 2.5.5 (level AAA) asks for 44 × 44 px [[Sources#^src-232|232]].
3. **New and low-literacy users:** Google's work with first-time internet users recommends offline-first apps and fewer text inputs. It warns against hierarchies that only language explains. Users reported memorising icons because they could not read the labels, so icons are paired with words [[Sources#^src-233|233]]. Google's voice-first playbook asks for simple, standard icons that are large on screen and reachable in one tap [[Sources#^src-234|234]]. ⚠ Part of this came through a third-party summary.
4. **Outdoor readability:** no controlled study comparing light and dark themes outdoors was found.
   - A practitioner guide for field-worker apps advises dark text on a light background at 7:1 or more. It also warns that bright blues and greens nearly vanish in direct sun [[Sources#^src-235|235]]. ⚠ This is practitioner opinion, not measured.
   - A 2026 lab study found that the brightness around a phone affects how well people tell colours apart. It argues contrast guidance should allow for surroundings, especially for subtle differences between light colours [[Sources#^src-236|236]].
5. **Showing offline and sync state:** Google's Open Health Stack guidelines for offline health apps recommend:
   - a status bar with offline, syncing, failed and completed states;
   - showing it only where data will change after sync;
   - not styling "offline" as an error, and telling users their changes will upload later [[Sources#^src-237|237]].

   This matches the review complaints in [[Field App Review Themes]] (themes 1–3).
6. **Devanagari text:** vowel signs (matras) attach above and below the consonant. W3C keeps the layout requirements for Devanagari, including a section on baselines and line height [[Sources#^src-238|238]]. ⚠ No line-height number was found, so any value we pick is a decision, not a sourced fact.
7. **Indian number format:** `Intl.NumberFormat('en-IN')` groups digits the Indian way (`1,23,456.789`). It does not produce lakh or crore short forms such as "1L"; those need our own code [[Sources#^src-239|239]] [[Sources#^src-240|240]].
8. **Colour-blind-safe palette:** the Okabe–Ito palette, from the Color Universal Design project, has eight colours: `#E69F00`, `#56B4E9`, `#009E73`, `#F0E442`, `#0072B2`, `#D55E00`, `#CC79A7`, `#000000` [[Sources#^src-241|241]].
9. **Wording of debt letters:** in a randomised trial, the Behavioural Insights Team rewrote Croydon's overpayment letters to be simpler, personal and action-focused. Repayment within 45 days rose by 14 % [[Sources#^src-242|242]]. A US Treasury trial of shorter, personal letters found no change in overall payment, though more people paid online [[Sources#^src-243|243]]. ⚠ The evidence is mixed. Plain and action-focused wording can help, but it is not a guaranteed lift.

## Why it matters for our build

- Findings 1, 2, 3 and 5 set touch sizes, icon-plus-label buttons and the sync indicator in [[Design System]]. They back the [[Differentiator Register#D5 Field-Proof App|D5]] promise.
- Findings 4 and 8 led to a light theme for the agent app, high-contrast text, and status shown by an icon and a word as well as a colour.
- Findings 6 and 7 set the type and number rules in [[Design System#5. Language|Design System § Language]].
- Finding 9 supports the plain, respectful tone required by [[Compliance Rules Register#CR-06 No harsh methods|CR-06]] and [[Compliance Rules Register#CR-15 Vernacular borrower communication|CR-15]]. It is not a claim that our wording raises collections (`S4` claim policy, [[Decision Log]]).
- Links: [[Research Report]] · [[Decision Log]] · [[Field App Review Themes]] · [[P1 Field Recovery Agent]]

## Open questions

- [ ] Test the agent app outdoors at midday on the team's lowest-spec phone (theme, contrast, glare). This is a team task for [[Build Plan]] §3, done with the Hindi and Marathi wording sessions (`T-09`).
- [ ] Pick a Devanagari line height by testing it on the phone, since no published value was found (finding 6).

## Sources

See `^src-231` to `^src-243` in [[Sources]].
