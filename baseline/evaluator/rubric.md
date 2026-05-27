# UI Design Evaluation Rubric

Score each dimension 1-5 using the anchors below.
Be strict. Reserve 5 for genuinely outstanding work.
A competent but unremarkable output scores 3.

---

## Design Quality (weight: 0.35)
Does the design feel like a coherent whole with a distinct identity?

5 - Every element serves a unified mood. Unmistakably intentional.
4 - Coherent identity with minor inconsistencies.
3 - Some coherence but parts feel disconnected or arbitrary.
2 - Generic structure with no distinct identity.
1 - Visually chaotic, broken, or completely incoherent.

---

## Originality (weight: 0.30)
Evidence of deliberate creative decisions vs AI defaults.

Automatic failures (score 1-2):
- Purple/blue gradients over white cards
- Generic blue CTA buttons
- Repetitive card grids as primary layout
- Stock hero with centered headline + subtitle + button
- No custom color personality

5 - Custom decisions throughout. A human designer would recognize the craft.
4 - Mostly distinctive with minor generic elements.
3 - Mix of custom and default decisions.
2 - Predominantly generic AI patterns.
1 - Pure template output with zero custom decisions.

---

## Craft (weight: 0.20)
Technical execution of design fundamentals.

5 - Flawless hierarchy, spacing, color harmony, contrast ratios.
4 - Strong fundamentals with one or two minor issues.
3 - Functional but noticeable craft gaps (inconsistent spacing, weak hierarchy).
2 - Multiple craft failures affecting readability or usability.
1 - Broken fundamentals (unreadable text, layout collapse, contrast failures).

---

## Brief Adherence (weight: 0.15)
Does the output match what the client brief asked for?

5 - All requirements met. Tone, content, and CTA perfectly aligned.
4 - Most requirements met with minor gaps.
3 - Core requirements met but details or tone missed.
2 - Partial adherence with key elements missing.
1 - Largely ignores the brief.

---

## Failure Mode Taxonomy
Use these specific labels in the failure_modes field:

**Color/Visual:**
generic_blue_cta, purple_gradient_hero, no_color_personality,
too_many_colors, clashing_colors, poor_contrast

**Layout:**
default_card_grid, centered_everything, no_visual_hierarchy,
wasted_whitespace, overcrowded, single_column_only

**Typography:**
system_font_only, no_size_hierarchy, too_many_fonts,
unreadable_body_text, no_emphasis_variation

**Originality:**
stock_hero_layout, ai_slop_pattern, template_clone,
no_custom_decisions, generic_icons

**Brief:**
missing_cta, wrong_tone, missing_sections, ignored_constraints
