# Noevanta Design System v1.0

**Status:** approved. Foundation implemented; page-level migration continues.

**Implemented so far:** the token layer (`frontend/src/styles/noevanta-tokens.css`), a legacy-utility bridge in `frontend/src/index.css`, the Tailwind theme mapping, the theme switch (`frontend/src/theme.js`, `ThemeToggle`), and the shared brand header. Application routes, APIs and product functionality are unchanged by the rebrand.

**Scope:** brand foundations, semantic colour system, typography, logo usage, spacing, components, motion and accessibility. This document remains the design reference.

**Current state:** the application is React + Vite + Tailwind. The target identity is light-first with a complete dark mode, replacing the earlier dark-first charcoal/teal look.

---

## 1. Brand philosophy and positioning

### 1.1 Name

**Noevanta** — from the supplied master logo. In prose: *Noevanta*. In the logo lockup: **NOEVANTA**.

Never write *NoeVanta*, *Noe Vanta* or *Noevanta AI* as the product name without owner approval.

### 1.2 Meaning

The supplied logo carries the line **BEYOND INFORMATION, UNDERSTANDING**. That is the brand's core idea: information is abundant; understanding is the product.

### 1.3 Positioning

A premium, intelligent, evidence-oriented learning platform for every subject.

Noevanta turns a learner's own material into understanding-based practice. It is not a chatbot, not a document summariser, and not a generic LMS.

### 1.4 Audience

High-school and university students, science and humanities learners, programming students, certification learners and multilingual learners. The identity must feel credible to a student and to an educator, in any subject.

### 1.5 Personality

- Premium intellectual
- Calm and refined
- Editorial and sophisticated
- Modern without being futuristic
- Trustworthy and academically credible
- Human and approachable
- Technologically capable without looking like a generic AI product

### 1.6 Philosophy

> Learning is not collecting answers. It is developing genuine understanding.

### 1.7 Taglines

| Use | Text | Rule |
|---|---|---|
| Master artwork | **BEYOND INFORMATION, UNDERSTANDING** | Fixed inside the supplied logo; never retypeset or alter |
| Product tagline | **Beyond information. Into understanding.** | Sentence case; use in marketing and metadata |
| Learning promise | **Learn. Understand. Master.** | Optional short promise; not a replacement for the product tagline |

### 1.8 Voice

- Clear, precise, unhurried.
- Evidence-first: say what is verified, what is uncertain and what is missing.
- Encouraging without praise inflation.
- Never claim more than the product does.
- Avoid "magic", "supercharge", "revolutionary", "AI-powered" as a personality.
- Errors are honest and actionable; never blame the learner.

### 1.9 What Noevanta is not

Not a generic AI chatbot. Not a neon AI startup. Not a gamified LMS. Not a medical/legal/financial authority. Not a replacement for a teacher.

---

## 2. Visual direction

**Selected direction:** Graphite & Electric Cobalt.

**Theme:** light-first, with a complete dark mode.

**Personality:** premium intellectual — calm, refined, editorial.

**Design philosophy:** editorial minimalism + modern technology + evidence-driven learning.

Intelligence should be communicated through:

1. **Typography and hierarchy** — a deliberate editorial serif for insight, a precise UI sans for work, a mono face for evidence.
2. **Whitespace and restraint** — generous margins, limited surfaces, few competing accents.
3. **Contrast and structure** — strong text contrast, thin rules, clear grouping.
4. **Controlled cobalt** — colour signals action, focus and evidence, never decoration.
5. **Real content** — questions, citations, page numbers and learner reasoning, not abstract AI imagery.

### 2.1 Strictly avoid

- Purple-to-blue gradients.
- Neon or glowing elements.
- Excessive glassmorphism.
- Random floating shapes.
- Generic AI brain illustrations.
- Overuse of rounded cards.
- Excessive shadows.
- Unnecessary gradients.
- Excessive animation.
- Repetitive dashboard card grids.
- Random colours for statistics.
- Generic stock illustrations.

### 2.2 The "editorial test"

Before shipping a screen, ask: *would this look at home in a well-designed academic journal or a premium publishing product?* If it looks like a generic SaaS dashboard or an AI chatbot, revise.

---

## 3. Official brand palette

These are the starting brand colours and must not be silently changed.

| Role | Name | Hex | Character |
|---|---|---|---|
| Core | Graphite | `#171B24` | Primary dark field, primary text in light mode |
| Core | Deep Cobalt | `#273D70` | Primary action, authoritative accent |
| Core | Electric Cobalt | `#5279D8` | Focus, selection, energy accent |
| Core | Accessible Blue | `#3E60B4` | Links and text-safe cobalt |
| Core | Cool Mist | `#E9EDF5` | Secondary surface, selection |
| Core | White | `#FFFFFF` | Primary light surface |

### 3.1 Usage proportions

Aim for roughly:

- **60%** neutral field: White / Cool Mist / Canvas in light; Graphite / deep surfaces in dark.
- **30%** text and structure: Graphite, secondary grey, borders.
- **10%** cobalt family: primary action, links, focus, a single data accent.

Electric Cobalt should be the rarest. If a screen has three cobalt elements competing, remove one.

### 3.2 Palette rules

- Deep Cobalt `#273D70` is the primary action colour. White text on it passes AA comfortably (10.56:1).
- Accessible Blue `#3E60B4` is the link/text cobalt. Electric Cobalt is **not** a normal-text colour.
- Electric Cobalt `#5279D8` is reserved for focus rings, selected indicators, icon accents, borders and large text.
- Do not use semantic colours decoratively. A green badge means success, not "this card looks nice".
- No colour is the only carrier of meaning.

---

## 4. Light-theme semantic tokens

Semantic tokens are the contract. Components must not hardcode raw palette values.

| Token | Value | Role |
|---|---|---|
| `--nv-bg-canvas` | `#F5F7FA` | Page background |
| `--nv-bg-surface` | `#FFFFFF` | Primary content surface |
| `--nv-bg-surface-secondary` | `#E9EDF5` | Secondary surface, code/citation blocks |
| `--nv-bg-surface-elevated` | `#FFFFFF` | Popovers, dialogs |
| `--nv-text-primary` | `#171B24` | Headings and body |
| `--nv-text-secondary` | `#526078` | Supporting copy |
| `--nv-text-muted` | `#667085` | Metadata |
| `--nv-text-disabled` | `#98A2B3` | Disabled only |
| `--nv-text-inverse` | `#FFFFFF` | On Deep Cobalt / dark fields |
| `--nv-border` | `#DCE2EB` | Decorative border |
| `--nv-border-subtle` | `#E9EDF5` | Dividers |
| `--nv-border-control` | `#667085` | Accessible control boundary (4.97:1) |
| `--nv-action` | `#273D70` | Primary action |
| `--nv-action-hover` | `#20345F` | Primary hover |
| `--nv-action-text` | `#FFFFFF` | Text on action |
| `--nv-link` | `#3E60B4` | Inline links |
| `--nv-focus` | `#5279D8` | Focus ring |
| `--nv-selection-bg` | `#E9EDF5` | Text selection |
| `--nv-selection-text` | `#171B24` | Text on selection |
| `--nv-overlay` | `rgb(23 27 36 / 0.48)` | Modal scrim |
| `--nv-skeleton` | `#E9EDF5` | Loading placeholder |
| `--nv-code-bg` | `#E9EDF5` | Code and citation surface |
| `--nv-code-text` | `#171B24` | Code text |

### 4.1 Light-mode rules

- The canvas is cool neutral, never pure white across a whole page.
- Surfaces are white; do not stack more than two white surfaces without a border or spacing change.
- Primary text is Graphite, not black.
- Use `--nv-border-control` for input/checkbox/radio boundaries; `--nv-border` is decorative.
- Focus rings must be visible on both surface and canvas.

---

## 5. Dark-theme semantic tokens

| Token | Value | Role |
|---|---|---|
| `--nv-bg-canvas` | `#11151D` | Page background |
| `--nv-bg-surface` | `#171B24` | Primary content surface |
| `--nv-bg-surface-secondary` | `#202633` | Secondary surface |
| `--nv-bg-surface-elevated` | `#252E3D` | Popovers, dialogs |
| `--nv-text-primary` | `#F2F4F8` | Headings and body |
| `--nv-text-secondary` | `#B8C2D2` | Supporting copy |
| `--nv-text-muted` | `#929EB1` | Metadata |
| `--nv-text-disabled` | `#68758A` | Disabled only |
| `--nv-text-inverse` | `#171B24` | On light fields |
| `--nv-border` | `#303A4B` | Decorative border |
| `--nv-border-subtle` | `#252E3D` | Dividers |
| `--nv-border-control` | `#929EB1` | Accessible control boundary (6.36:1) |
| `--nv-action` | `#273D70` | Primary action |
| `--nv-action-hover` | `#304D83` | Primary hover |
| `--nv-action-text` | `#FFFFFF` | Text on action |
| `--nv-link` | `#8EA9F4` | Inline links |
| `--nv-focus` | `#8EA9F4` | Focus ring |
| `--nv-selection-bg` | `#273D70` | Text selection |
| `--nv-selection-text` | `#F2F4F8` | Text on selection |
| `--nv-overlay` | `rgb(0 0 0 / 0.60)` | Modal scrim |
| `--nv-skeleton` | `#252E3D` | Loading placeholder |
| `--nv-code-bg` | `#202633` | Code and citation surface |
| `--nv-code-text` | `#F2F4F8` | Code text |

### 5.1 Dark-mode rules

- Dark mode is not an inversion. Surfaces step upward in lightness: canvas `#11151D` → surface `#171B24` → secondary `#202633` → elevated `#252E3D`.
- Deep Cobalt remains the action colour; do not replace it with Electric Cobalt in dark mode.
- Borders are muted but still visible. Interactive boundaries use the lighter control border.
- Avoid pure black and pure white text.

---

## 6. Semantic status colours

Status colour is a role, not decoration. Every status must also carry a **label**, and preferably an **icon**.

| Role | Light | Dark | Typical use |
|---|---|---|---|
| Success | `#1F6B4D` | `#B6E3C9` | Verified citation, mastered |
| Warning | `#9A5B13` | `#F2C78F` | Partial answer, review due |
| Error | `#B23A45` | `#F0B8BD` | Incorrect answer, upload failure |
| Information | `#3E60B4` | `#8EA9F4` | Neutral guidance, external knowledge |

### 6.1 Status surfaces

Use low-chroma tints derived from the status colour, for example:

```css
background: color-mix(in srgb, var(--nv-status-success) 10%, var(--nv-bg-surface));
border-color: color-mix(in srgb, var(--nv-status-success) 35%, var(--nv-bg-surface));
```

No additional brand hex values are introduced. If a browser lacks `color-mix`, fall back to the neutral surface plus a coloured 1px border and icon.

### 6.2 Status rules

- Never use red/green alone. Pair with text such as **MASTERED**, **PARTIAL**, **MISCONCEPTION**, **Verified**, **Not in notes**.
- Do not use success green for a generic positive number; it means an evaluated state.
- Do not use error red for a learner's honest uncertainty. Use information/neutral.
- `INSUFFICIENT EVIDENCE` is a neutral/information state, not an error.

---

## 7. Typography system

### 7.1 Three-font system

| Role | Font | Use |
|---|---|---|
| Editorial | **Newsreader** | Major page titles, brand storytelling, editorial introductions, important learning insights. Use sparingly. |
| Interface | **Inter** | Navigation, buttons, forms, paragraphs, cards, questions, feedback, general UI. Dominant font. |
| Technical | **IBM Plex Mono** | Code, citations, page references, technical identifiers, structured evidence, execution replay. |

### 7.2 Fallback stacks

```css
--nv-font-editorial: "Newsreader", Georgia, "Times New Roman", serif;
--nv-font-ui: "Inter", "Noto Sans Tamil", system-ui, -apple-system, "Segoe UI", sans-serif;
--nv-font-mono: "IBM Plex Mono", "JetBrains Mono", "Fira Code", ui-monospace, monospace;
```

Tamil note: Newsreader and IBM Plex Mono do not cover Tamil. Tamil headings and code comments fall back to **Noto Sans Tamil**. Do not fake Tamil in a serif face; accept the sans fallback and keep line-height generous (1.7).

### 7.3 Weights

- Newsreader: 400 regular, 500 medium, 600 semibold. No italics for UI labels; italic only for editorial emphasis.
- Inter: 400, 500, 600, 700. Never use 700 for long body copy.
- IBM Plex Mono: 400, 500.

### 7.4 Scale

| Token | Size / line-height | Weight | Tracking | Use |
|---|---|---|---|---|
| `display-xl` | 60 / 64 | 500 Newsreader | -0.02em | Landing hero only |
| `display` | 48 / 56 | 500 Newsreader | -0.02em | Major brand moments |
| `page` | 36 / 44 | 500 Newsreader | -0.015em | Page title |
| `section` | 26 / 34 | 500 Newsreader | -0.01em | Section heading |
| `component` | 18 / 26 | 600 Inter | -0.005em | Card/dialog heading |
| `body-lg` | 16 / 26 | 400 Inter | 0 | Question text, reading |
| `body` | 15 / 24 | 400 Inter | 0 | Default UI |
| `support` | 13 / 20 | 400 Inter | 0 | Supporting copy |
| `meta` | 12 / 18 | 500 Inter | 0.01em | Metadata |
| `label` | 11 / 16 | 600 Inter | 0.08em uppercase | Overline labels only |
| `mono` | 13 / 20 | 400 IBM Plex Mono | 0 | Code, citations |
| `mono-sm` | 11 / 18 | 400 IBM Plex Mono | 0.01em | Page refs, IDs |

### 7.5 Responsive type

```css
--nv-text-display-xl: clamp(2.75rem, 5vw, 3.75rem);
--nv-text-page: clamp(2rem, 3.5vw, 2.375rem);
--nv-text-section: clamp(1.375rem, 2vw, 1.625rem);
```

### 7.6 Typography rules

- Sentence case for headings, buttons, labels and tabs.
- Uppercase only for short overlines (≤4 words) with 0.08em tracking.
- Body line length 60–75ch; question text 45–70ch.
- Never centre long paragraphs.
- Avoid more than three type sizes in one component.
- Use tabular numerals (`font-variant-numeric: tabular-nums`) for scores, page numbers and mastery percentages.
- Do not use the editorial serif for buttons, inputs, tables or dense UI.

---

## 8. Logo system

### 8.1 Supplied master asset

The official logo is the supplied artwork, now stored at:

`frontend/src/assets/brand/noevanta-logo.jpeg`

Observed properties:

- 1600 × 1251 px, aspect ratio **1.279:1**.
- JPEG, approximately 59 KB.
- Dark graphite field with a fine grid.
- White circular orbital ring with two diagonal tick marks.
- Large central geometric **N**.
- **NOEVANTA** set on a circular path at the upper right.
- **BEYOND INFORMATION, UNDERSTANDING** set on a lower arc.

The master is a **seal/badge**: it contains the symbol, wordmark and tagline together. The application renders it as the transparent, scalable `NoevantaLogo` SVG component (`full` and `icon` variants) with `currentColor`; this is a UI rendering of the supplied identity, not a new mark. The raster masters remain authoritative for geometry and wording.

### 8.2 Non-negotiable rules

1. Never redraw, re-letter, recolour, invert, key out the background, or "clean up" the supplied logo.
2. Never reconstruct it in SVG or CSS. Engineering always uses the supplied raster (or an owner-approved vector export).
3. Never stretch, squeeze, rotate, crop or outline it.
4. Never place it on a busy photograph or a low-contrast field.
5. Never place it inside a shape that clips the circular lettering.

### 8.3 Background behaviour

Because the artwork contains a baked-in dark field:

- On dark surfaces, place it directly; the field blends with Graphite.
- On light surfaces, place it on a **Graphite brand plaque** (`#171B24`) with 8–12px padding and a 10–14px radius. This is not an added background to the artwork; it is a containing surface.
- Never place the dark seal directly on white and call it a "light variant".
- A true light-background or monochrome variant must be produced and approved by the owner from the original source.

### 8.4 Clear space

Let **H** be the displayed height of the full logo.

- Minimum clear space: **0.25 × H** on all sides.
- No text, icon, border or button edge inside that area.
- In navigation, keep at least 12px between the seal and the typographic wordmark.

### 8.5 Minimum sizes

| Placement | Minimum | Reason |
|---|---|---|
| Decorative seal beside the typographic wordmark | 32px height | The name is carried by type |
| Navigation seal | 36–40px height | Balanced with 16px UI text |
| Standalone seal where the circular text must be read | 96px height | Legibility of the wordmark ring |
| Landing/hero seal | 160px height or larger | Intended showcase size |
| Favicon/app icon | Owner-approved export only | The full seal is illegible at 16px |

Do not crop the seal to make a favicon. A compact app icon must be an approved derivative.

### 8.6 Aspect-ratio-aware placement

The master is 1.279:1, not square.

- Always size by height and let width follow: `height: 36px; width: auto`.
- Do not force it into a square `width == height` box. `object-contain` prevents distortion but creates unnecessary letterboxing and weak optical alignment.
- Reserve the real aspect ratio in layout to avoid shift: `aspect-ratio: 1.279`.

This is an implementation note for the approved migration. The current integration point exists but is not changed by this specification.

### 8.7 Lockups and variants

| Variant | Status | Guidance |
|---|---|---|
| Full seal (master) | **Supplied** | Primary brand moment, hero, dark plaque |
| Typographic wordmark | **Defined** | "NOEVANTA" uppercase, Inter 600, tracking 0.08–0.12em; or "Noevanta" sentence case for UI |
| Horizontal lockup | **Defined** | Seal left + typographic wordmark right, 12px gap, vertically centred. Use when the seal is small. |
| Standalone symbol | **Owner-approved derivative required** | The N-ring without circular text; must come from the original vector source |
| Compact app icon | **Owner-approved derivative required** | N-ring on Graphite; no invented geometry |
| Monochrome | **Owner-approved derivative required** | White-on-transparent and Graphite-on-transparent |
| Light-background variant | **Owner-approved derivative required** | Do not auto-invert the JPEG |
| Favicon | **Provisional in code** | Current `favicon.svg` is a placeholder monogram; replace with an approved export |

Engineering may implement the lockup and typographic wordmark. Engineering may **not** invent the symbol, app icon, monochrome or favicon variants.

### 8.8 Geometry documentation

The supplied seal's internal geometry is locked to the artwork. Do not measure and rebuild it. The construction intent is:

- A near-circular orbital ring, open at two points.
- Two diagonal ticks crossing the ring's opening at roughly opposite quadrants.
- A heavy geometric N centred inside the ring.
- The wordmark follows the upper-right arc; the tagline follows the lower-left arc.

Exact vector proportions must come from the original designer's source file. Any claim of exact ratios in code would be invented, so this specification deliberately does not state them.

### 8.9 Logo misuse

| Don't | Why |
|---|---|
| Stretch to fill a square | Distorts the seal and lettering |
| Put the dark seal on white without a plaque | The baked-in field looks like a mistake |
| Remove the circular text | Destroys the official mark |
| Invert or recolour | Changes the identity |
| Add glow/shadow | Contradicts the restrained direction |
| Use as a bullet or loading spinner | It is a brand asset, not an icon |
| Recreate with CSS text | Inevitably wrong spacing and letterforms |

---

## 9. Iconography

- Preserve the existing **Lucide** family. Do not mix icon families.
- Stroke width: 1.75 default; 2 for 16px optical correction.
- Sizes: 14 inline with metadata, 16 in dense UI, 18–20 in buttons, 24 in section headers.
- Icons inherit `currentColor`; never hardcode a second colour inside an icon.
- Icons in buttons are decorative unless the button has no visible text, in which case the button needs an accessible name.
- Do not use emoji as interface icons.
- Do not use the Noevanta seal as a navigation icon, bullet or avatar.

Illustrations are rare. Prefer:

- Page-map diagrams.
- Evidence and citation structures.
- Simple line diagrams of a learning loop.

Never use AI brains, robot heads, graduation caps, lightbulbs or floating stock shapes.

---

## 10. Spacing, grid and geometry

### 10.1 Spacing scale

`4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80` px.

| Token | Value | Typical use |
|---|---|---|
| `space-1` | 4 | Icon gap, tight inline |
| `space-2` | 8 | Label to input, badge padding |
| `space-3` | 12 | Button vertical padding, list gap |
| `space-4` | 16 | Card padding mobile, form gap |
| `space-5` | 20 | Card padding |
| `space-6` | 24 | Section inner gap, grid gutter mobile |
| `space-8` | 32 | Page padding desktop, block gap |
| `space-10` | 40 | Large block gap |
| `space-12` | 48 | Page padding wide, section gap |
| `space-16` | 64 | Section spacing desktop |
| `space-20` | 80 | Editorial section spacing |

### 10.2 Layout

| Token | Value |
|---|---|
| `--nv-container-app` | `1440px` |
| `--nv-container-editorial` | `1200px` |
| `--nv-reading` | `760px` |
| `--nv-sidebar` | `300px` |
| `--nv-grid-gutter` | `24px` desktop, `16px` mobile |
| `--nv-page-padding` | `16px` mobile, `24px` tablet, `32px` desktop, `48px` wide |

### 10.3 Grid

- Desktop ≥1024: 12 columns.
- Tablet 768–1023: 8 columns.
- Mobile <768: 4 columns.
- Study workspace: material/sidebar 4 columns, learning pane 8 columns on desktop; stacked below 1024.
- Reading content should not exceed `--nv-reading` even when the container is wider.

### 10.4 Vertical rhythm

- Section gap: 64px desktop, 40px mobile.
- Heading to body: 12–16px.
- Body paragraph gap: 12px.
- Card internal stack: 12/16/24.
- Form field gap: 16px; field label to input: 8px.

### 10.5 Breakpoints

`sm 640`, `md 768`, `lg 1024`, `xl 1280`, `2xl 1536` (Tailwind-compatible with the existing stack).

---

## 11. Border, radius and elevation

### 11.1 Radius

| Token | Value | Use |
|---|---|---|
| `radius-sm` | 6px | Badges, small controls, tags |
| `radius-md` | 10px | Buttons, inputs, selects |
| `radius-lg` | 14px | Cards, question blocks |
| `radius-xl` | 20px | Major surfaces, dialogs |
| `radius-full` | 999px | Avatars, dots only |

Rules: never exceed 20px on a rectangle; do not use pills for every chip; one radius family per component.

### 11.2 Borders

- Default width: 1px.
- Decorative divider: `--nv-border` / `--nv-border-subtle`.
- Interactive boundary: `--nv-border-control` (3:1+).
- Never use a 1px border as the only selected-state signal; add background or indicator.

### 11.3 Elevation

Prefer borders and surface steps. Shadows are optional and quiet.

```css
--nv-shadow-1: 0 1px 2px rgb(23 27 36 / 0.06), 0 1px 3px rgb(23 27 36 / 0.08);
--nv-shadow-2: 0 4px 12px rgb(23 27 36 / 0.08), 0 1px 3px rgb(23 27 36 / 0.06);
--nv-shadow-3: 0 12px 32px rgb(23 27 36 / 0.12);
```

Dark mode:

```css
--nv-shadow-1: 0 1px 2px rgb(0 0 0 / 0.35);
--nv-shadow-2: 0 6px 20px rgb(0 0 0 / 0.45);
--nv-shadow-3: 0 16px 40px rgb(0 0 0 / 0.55);
```

Elevation levels: `0` flat (default), `1` card, `2` popover/dropdown, `3` dialog. No shadow on buttons.

---

## 12. Component design principles

These are visual rules for future implementation. No components are changed here.

### 12.1 Buttons

| Variant | Background | Text | Border | Hover |
|---|---|---|---|---|
| Primary | `--nv-action` | `--nv-action-text` | none | `--nv-action-hover` |
| Secondary | transparent | `--nv-text-primary` | `--nv-border-control` | `--nv-bg-surface-secondary` |
| Ghost | transparent | `--nv-text-secondary` | transparent | `--nv-bg-surface-secondary` |
| Destructive | transparent | `--nv-status-error` | error 40% | error 10% tint |

- Type: Inter 500, 14/20. Padding 12×20 (md), 8×14 (sm), 14×24 (lg). Radius 10.
- Focus: 2px `--nv-focus` ring, 2px offset. Never remove it.
- Disabled: `--nv-bg-surface-secondary`, `--nv-text-disabled`, no shadow, `cursor: not-allowed`.
- No gradients, no glow, no shadow on buttons. Active state may translate 1px.
- Dark mode uses the same semantic tokens (`--nv-action-hover` changes).
- Icon + label gap: 8px.

### 12.2 Text inputs and textareas

- Surface `--nv-bg-surface`, 1px `--nv-border-control`, radius 10, padding 12×14, Inter 15/24.
- Label above, Inter 500 13/20; optional helper 13/20 muted.
- Placeholder is an example, never the label.
- Hover: border `--nv-text-muted`.
- Focus: border `--nv-focus` + 2px ring at 20% (or ring with offset), no layout shift.
- Error: border `--nv-status-error`, message with icon and `aria-describedby`.
- Disabled: secondary surface, disabled text, no hover.
- Textarea min-height 120px; resize vertical.
- Dark mode resolves automatically.

### 12.3 Search fields

- Input with a leading 16px search icon, no heavy container.
- `type="search"`, visible label or `aria-label`.
- Results announce count via live region.
- No instant AI search without explicit submit in learning workflows.

### 12.4 Dropdowns and selects

- Trigger matches input height and radius.
- Menu: elevated surface, 1px border, radius 14, shadow 2, max-height 320, internal scroll.
- Option height 36–40; selected option uses Cool Mist / cobalt indicator, not colour alone.
- Keyboard: Enter/Space opens, arrows move, Escape closes, focus returns to trigger.
- Dark mode: elevated surface `#252E3D`.

### 12.3 Navigation

- Top bar: 64px desktop, 56px mobile; brand left, actions right.
- Item: Inter 500 14/20, 8×12 padding, radius 10.
- Active: 2px bottom indicator or subtle surface, plus `aria-current="page"`.
- Inactive hover: secondary surface only.
- No more than 6 primary items; overflow into a menu.
- Mobile: collapse to a menu, never squeeze labels below 12px.

### 12.5 Tabs

- Underline indicator, 2px, `--nv-action` or `--nv-focus`.
- Label Inter 500 14/20; count in mono if numeric.
- Inactive: secondary text; hover: primary text.
- Keyboard arrow navigation, `role="tablist"`.
- No pill tabs unless the whole product uses pills.

### 12.6 Dialogs

- Overlay `--nv-overlay`; panel elevated surface, radius 20, shadow 3, max-width 560, padding 24.
- Title: Newsreader 26/34 or Inter 18/26 depending on weight.
- Close button 44×44 target.
- Focus trapped; Escape closes; focus returns to trigger.
- Entry: opacity + 8px translate, 200ms; exit 150ms.
- Destructive confirmation: explicit object name and irreversible consequence.

### 12.7 Tooltips

- Only for supplementary clarification, never for essential labels.
- Elevated surface, 1px border, radius 6, padding 6×8, Inter 12/18.
- 300ms show delay, dismiss on Escape/blur.
- Must not cover the referenced control.

### 12.8 Progress indicators

- Prefer determinate bars for mastery and upload progress.
- Track `--nv-bg-surface-secondary`; fill `--nv-action` (or status colour when semantic).
- Height 6px, radius full only for the bar.
- Always pair with a numeric label or status text.
- Indeterminate spinner only for unknown waits; 16–20px, 1.5px stroke.
- Mastery percentages must include the word "mastery" and the attempt count; never imply a grade.

### 12.9 Status badges

- Radius 6, padding 4×8, Inter 600 11/16, uppercase only for the status word.
- Background: 10% status tint; text: full status colour; border: 35% status.
- Include an icon where space allows.
- Never colour-only. Never use a badge for a non-status label.

### 12.10 Notifications and inline messages

- Inline message > toast for learning feedback.
- Structure: icon, short title, one sentence, optional action.
- Info: neutral surface + info border; success/warning/error use status roles.
- Toast: bottom-right, elevated, max-width 360, auto-dismiss 5s only for non-critical, persistent for errors.
- Do not use red for a provider outage the learner did not cause; use warning/info with an honest retry message.

### 12.11 Empty states

- Short explanation + one primary action + optional secondary link.
- Use an icon from Lucide, not an illustration unless it clarifies.
- No fake data, no testimonial, no decorative gradient.
- Example: "No material yet. Upload a PDF or paste text to start."

### 12.12 Loading states

- Skeletons match the final layout (text lines, card blocks) and use `--nv-skeleton`.
- Spinner for short unknown waits; progress bar for uploads.
- Announce with `aria-busy` and a live region ("Generating a grounded question…").
- After 8s, add a reassuring sentence; after 20s, offer cancel/retry if the request supports it.
- Reduced motion: static skeleton, no shimmer.

### 12.13 Error states

- State what failed, what was preserved, and what to do next.
- Provider outage: "The AI providers are temporarily unavailable. Your session and answers are saved. Retry in a moment."
- Never show raw stack traces, provider keys or internal paths.
- Distinguish validation, permission, quota and network errors.
- Include a retry action where safe.

### 12.14 Content containers

- Use a card only when content is a discrete object (a question, a document, a receipt).
- Do not wrap every paragraph in a card.
- Surface: white / Graphite, 1px border, radius 14, padding 16–24, shadow 0–1.
- Section headers may be outside the card.
- Avoid nested cards more than one level deep.

### 12.15 Evidence and citation blocks

- Background `--nv-code-bg`; 1px border; radius 10; padding 12–16.
- Quote: IBM Plex Mono 12–13/20, italic optional but not both italic and low contrast.
- Page reference: mono 11/18, secondary; format `p. 12` or `pp. 12–13`.
- Verified state: success icon + "Verified" + page. Unverified: warning icon + "Not verified" + reason. Never show an unverified quote as verified.
- Separate the learner's claim from the source quote with a rule and labels.
- Do not truncate a quote mid-word without an ellipsis and a "view source" affordance.

### 12.16 Learning feedback

- Lead with the evaluation status, then the reasoning.
- Order: status + score → one-sentence diagnosis → correct points → missing points → incorrect claims → hint → evidence.
- Use a warm, direct tone. Never "Wrong!" alone.
- Keep MASTERED feedback short; keep MISCONCEPTION feedback specific and non-judgemental.
- Always separate "technically incorrect" from "not in your material".

### 12.17 Code and execution replay panels

- Code: IBM Plex Mono 13/20, `--nv-code-bg`, line numbers in muted mono, active line with a 3px cobalt left rule and 8% tint (not neon).
- Replay: two-pane layout; code left, prediction right; independent scroll; min-height 320, max 60vh; stack below 1024.
- Prediction controls: clear primary action, disabled until input, explicit reveal after submit.
- Stable dimensions: reserve header/footer heights; no layout jump when values change.
- Never execute untrusted code on the backend; the UI states when a trace is static AI analysis.

---

## 13. Motion and interaction

| Token | Value | Use |
|---|---|---|
| `duration-micro` | 140ms | Hover, press, checkbox |
| `duration-standard` | 200ms | Menus, tabs, small panels |
| `duration-large` | 280ms | Dialogs, page-level transitions |
| `ease-standard` | `cubic-bezier(0.2, 0, 0, 1)` | Enter and move |
| `ease-exit` | `cubic-bezier(0.4, 0, 1, 1)` | Dismiss |

Rules:

- Motion gives feedback, never decoration.
- Hover: colour/border only, 140ms.
- Focus: ring appears immediately or within 120ms; never animated away.
- Dialog: overlay fade 150ms, panel 200ms with 8px translate.
- Page transitions: ≤250ms fade/translate; no sliding carousels.
- Loading: spinner rotation is the only continuous loop allowed; no floating/glowing loops.
- Progress: width transition 200ms.
- Respect `prefers-reduced-motion: reduce`: remove transforms/parallax, keep opacity changes ≤150ms or make them instant; stop shimmer and looping animation.
- No animation may block input or delay reading.

---

## 14. Accessibility rules

**Target:** WCAG 2.2 AA.

### 14.1 Verified contrast results

Computed with the WCAG relative-luminance formula.

| Pair | Ratio | Verdict / rule |
|---|---:|---|
| Graphite on Canvas (light) | 16.06:1 | Pass |
| Graphite on White | 17.23:1 | Pass |
| Secondary text `#526078` on White | 6.36:1 | Pass |
| Secondary text on Canvas | 5.92:1 | Pass |
| Muted `#667085` on White | 4.97:1 | Pass |
| Muted on Canvas | 4.64:1 | Pass |
| Disabled `#98A2B3` on White | 2.58:1 | Exempt for disabled; never the only cue |
| White on Deep Cobalt `#273D70` | 10.56:1 | Pass |
| Link `#3E60B4` on White | 5.94:1 | Pass |
| Electric Cobalt `#5279D8` on White | **4.13:1** | **Fail normal text**; large text/UI only |
| Electric Cobalt on Graphite | 4.17:1 | Large/UI only |
| White on Electric Cobalt | **4.13:1** | **Fail normal text**; do not use for body labels |
| Focus ring `#5279D8` vs White | 4.13:1 | Pass ≥3:1 for UI |
| Focus ring vs Canvas | 3.85:1 | Pass ≥3:1 |
| Success `#1F6B4D` on White | 6.42:1 | Pass |
| Warning `#9A5B13` on White | 5.41:1 | Pass |
| Error `#B23A45` on White | 5.86:1 | Pass |
| Information on White | 5.94:1 | Pass |
| Decorative border `#DCE2EB` on White | **1.30:1** | Decorative only; **not** for control boundaries |
| Off-white `#F2F4F8` on Dark Canvas | 16.60:1 | Pass |
| Off-white on Dark Surface | 15.65:1 | Pass |
| Secondary `#B8C2D2` on Dark Surface | 9.59:1 | Pass |
| Muted `#929EB1` on Dark Surface | 6.36:1 | Pass |
| Disabled `#68758A` on Dark Surface | 3.69:1 | Exempt for disabled |
| Link `#8EA9F4` on Dark Surface | 7.49:1 | Pass |
| Dark focus ring vs Surface | 7.49:1 | Pass |
| Dark success `#B6E3C9` on Surface | 12.16:1 | Pass |
| Dark warning `#F2C78F` on Surface | 10.95:1 | Pass |
| Dark error `#F0B8BD` on Surface | 10.09:1 | Pass |
| Decorative border `#303A4B` on Dark Surface | **1.50:1** | Decorative only; **not** for control boundaries |

### 14.2 Resulting rules (no palette change)

- **Links and normal text:** use Accessible Blue `#3E60B4` in light mode and `#8EA9F4` in dark mode. Never Electric Cobalt for normal-size text.
- **Electric Cobalt:** focus rings, icons, selected indicators, borders and large text only. If white text sits on it, the text must be large (≥24px, or ≥18.66px bold).
- **Control boundaries:** use `#667085` in light mode (4.97:1) and `#929EB1` in dark mode (6.36:1). `#DCE2EB` and `#303A4B` are dividers and decorative borders only.
- **Disabled:** contrast exemption applies, but disabled controls must also be non-interactive and labelled; never use low-contrast text for enabled content.
- **Status:** colour + label + icon. Test with a colour-blind simulation.

### 14.3 Other requirements

- **Focus:** visible 2px ring with 2px offset; never `outline: none` without a replacement.
- **Keyboard:** logical order; no traps; Escape closes overlays; arrow keys for tabs/menus; Enter submits; skip link to main content.
- **Forms:** visible labels, `aria-describedby` for help and errors, `aria-invalid`, error text that says how to fix.
- **Status messages:** `aria-live="polite"` for AI results and uploads; `assertive` only for urgent errors.
- **Touch targets:** minimum 24×24 (WCAG 2.2), design target 44×44.
- **Text spacing:** must survive 1.5 line height, 0.12em paragraph spacing, 0.16em word spacing without clipping.
- **Zoom/reflow:** usable at 200% zoom and 320px width without horizontal scroll.
- **Motion:** honour reduced motion.
- **Tamil:** Noto Sans Tamil, line-height ≥1.7, no truncation of vowel signs; test in buttons and badges.
- **No colour-only meaning** anywhere, including mastery bars and citation status.
- **Semantics:** one h1 per page, landmarks, labelled buttons, alt text for informative images; the logo is decorative when the name is adjacent.

---

## 15. Responsive design principles

- Mobile-first; content decides the breakpoint, not the device brand.
- No horizontal page scrolling at 320px.
- Text measure narrows on mobile; font sizes use `clamp()` rather than abrupt jumps.
- Navigation collapses before labels wrap into two lines; no icon-only nav without accessible names.
- Workspace: editor and viva stack below 1024px; material sidebar becomes a collapsible section or a top panel.
- Execution Replay: panes stack; each keeps an independent scroll region with a stable min-height.
- Tables: prefer stacked definition rows on mobile over tiny text; if a table must scroll, contain it and show an affordance.
- Dialogs become full-width sheets with 16px margins below 640px.
- Touch: 44px targets; no hover-only actions.
- Logo: 32px height mobile, 36px tablet, 40px desktop; width auto.
- Print (receipt): light theme, no navigation, no shadows; preserve quotations and page references.

---

## 16. Brand usage rules

### 16.1 Name and wordmark

- Prose: **Noevanta**.
- Wordmark: **NOEVANTA** (uppercase, tracked).
- Do not add "AI", "Labs", "App" or a descriptor to the name without approval.
- Do not translate the name.
- Do not abbreviate to "NV" in public UI.

### 16.2 Tagline

- Master artwork tagline is fixed: *BEYOND INFORMATION, UNDERSTANDING*.
- Product copy: *Beyond information. Into understanding.*
- Keep the exact punctuation when quoting the tagline.
- Do not set the tagline in the circular position yourself; that is part of the artwork.

### 16.3 Colour ownership

- Graphite and Cool Mist own the field.
- Deep Cobalt owns action.
- Electric Cobalt owns focus/selection.
- Accessible Blue owns links.
- Status colours own status only.

### 16.4 Co-branding

- Equal visual height, separated by a 1px rule or 24px gap.
- No partner logo inside the Noevanta seal's clear space.
- No combined lockup without owner approval.

### 16.5 Legacy naming

Internal identifiers may remain `codetrace` (cookie, database, API routes, deployment service). They must never appear in learner-facing copy. Do not rename infrastructure as part of a visual rebrand.

### 16.6 Attribution

Footer or about copy: "© Noevanta" + current year. Do not claim a legal entity or jurisdiction that has not been established.

---

## 17. Do's and don'ts

| Do | Don't |
|---|---|
| Lead with typography and whitespace | Cover the page in gradient cards |
| Use Deep Cobalt for the main action | Use Electric Cobalt behind white body text |
| Use Accessible Blue for links | Use Electric Cobalt for normal text |
| Keep one primary action per view | Compete with three cobalt buttons |
| Use the seal on a Graphite plaque in light mode | Put the dark seal on white and call it a light variant |
| Use `#667085` / `#929EB1` for control borders | Use decorative `#DCE2EB` / `#303A4B` for input boundaries |
| Pair status colour with a label and icon | Rely on red/green alone |
| Use Newsreader for insight, Inter for work | Set a whole dashboard in serif |
| Use mono for evidence and code | Use mono for buttons |
| Keep cards for discrete objects | Wrap every paragraph in a card |
| Show verified evidence with page numbers | Show an unverified quote as verified |
| Respect reduced motion | Add floating/glowing loops |
| Support 320px and 200% zoom | Hide critical labels on mobile |
| Retain legacy infrastructure names internally | Show "CodeTrace" in the learner UI |
| Use real empty and error states | Use fake analytics or testimonials |

---

## 18. Implementation notes and approval gates

This document intentionally does not modify the application. When approved, migration should be phased:

1. Add the token file (`docs/brand/noevanta-tokens.css`) to the app's style layer and map Tailwind theme extensions to semantic tokens.
2. Load Newsreader, Inter and IBM Plex Mono (with Noto Sans Tamil retained).
3. Convert shared primitives (button, input, surface, badge, citation block).
4. Convert one page at a time: Landing → Study → Workspace → Dashboard → Replay.
5. Add a theme switch with persisted preference and `prefers-color-scheme` default.
6. Verify every screen in light and dark at 320/768/1440 and with reduced motion.
7. Re-run unit, build and browser tests.

**Approval requested for:**

- The logo's dark-field handling in light mode (Graphite plaque).
- The accessibility usage restrictions on Electric Cobalt.
- Using `#667085` / `#929EB1` for interactive boundaries.
- The typographic wordmark treatment and the seal-plus-wordmark lockup.
- Adding Newsreader and IBM Plex Mono while keeping Inter as the dominant face.
- Owner-provided exports for the symbol, monochrome, app icon and favicon variants.

---

## Appendix A — Contrast method

Ratios use the WCAG 2.x relative-luminance formula:

```
L = 0.2126 R + 0.7152 G + 0.0722 B
ratio = (Lmax + 0.05) / (Lmin + 0.05)
```

Normal text requires 4.5:1; large text (≥24px, or ≥18.66px bold) and UI components require 3:1. Disabled controls are exempt but must remain understandable.

## Appendix B — Token file

The reference CSS variable specification is in [`noevanta-tokens.css`](./noevanta-tokens.css). The application imports the same token names from `frontend/src/styles/noevanta-tokens.css`; a legacy-utility bridge in `frontend/src/index.css` maps existing component classes onto those tokens during the phased migration.
