# SMART E-HEALTH PLATFORM - CSS PROPERTIES MASTER GUIDE
### Complete Reference: Why We Use Each CSS Property and How It Works

This guide serves as a comprehensive educational reference for the Smart E-Health Platform stylesheets. Every property used in the project's CSS files is explained in depth with both its practical purpose (**Why we use it**) and its browser rendering mechanism (**How it works**).

---

## Table of Contents
1. [The CSS Box Model Fundamentals](#1-the-css-box-model-fundamentals)
2. [Layout & Flexbox Properties](#2-layout--flexbox-properties)
3. [Grid Layout Properties](#3-grid-layout-properties)
4. [Positioning & Stacking](#4-positioning--stacking)
5. [Dimensions & Box Sizing](#5-dimensions--box-sizing)
6. [Spacing (Margins & Padding)](#6-spacing-margins--padding)
7. [Borders & Rounded Corners](#7-borders--rounded-corners)
8. [Backgrounds & Surface Effects](#8-backgrounds--surface-effects)
9. [Typography & Text Styling](#9-typography--text-styling)
10. [Transforms, Transitions & Animations](#10-transforms-transitions--animations)
11. [Overflow, Scrolling & Snapping](#11-overflow-scrolling--snapping)
12. [Interactivity, Focus & Pseudo Elements](#12-interactivity-focus--pseudo-elements)
13. [CSS Custom Properties (Variables)](#13-css-custom-properties-variables)
14. [Alphabetical Quick Index](#14-alphabetical-quick-index)

---

## 1. The CSS Box Model Fundamentals

Every HTML element rendered in a web browser is modeled as a rectangular box consisting of four concentric layers:
1. **Content**: The inner text, image, or child elements.
2. **Padding**: Transparent inner spacing between content and the border.
3. **Border**: The stroke line enclosing padding and content.
4. **Margin**: Transparent outer space separating the element from surrounding neighbors.

```
+---------------------------------------------------+
|                     MARGIN                        |
|   +-------------------------------------------+   |
|   |                 BORDER                    |   |
|   |   +-----------------------------------+   |   |
|   |   |             PADDING               |   |   |
|   |   |   +---------------------------+   |   |   |
|   |   |   |          CONTENT          |   |   |   |
|   |   |   +---------------------------+   |   |   |
|   |   +-----------------------------------+   |   |
|   +-------------------------------------------+   |
+---------------------------------------------------+
```

---

## 2. Layout & Flexbox Properties

### `display`
- **Why we use it**: Controls how an element formats itself and its direct child components. Allows turning a simple container into a dynamic row, column, grid, or hiding elements completely.
- **How it works**: Establishes the element's inner and outer layout formatting contexts. For example:
  - `flex`: Activates flexbox context so children become flexible items.
  - `grid`: Activates two-dimensional grid layout.
  - `block`: Makes element start on a new line and span full available width.
  - `inline-flex`: Behaves like flex internally but fits inline with text.
  - `none`: Completely removes the element and its children from the visual render tree without taking up space.

### `flex-direction`
- **Why we use it**: Determines the direction of the main axis in a flex container (horizontal row vs. vertical column).
- **How it works**: Directs child elements along the chosen axis:
  - `row` (default): Places child items left-to-right in a horizontal line.
  - `column`: Stacks child items vertically from top to bottom (used in cards and forms).
  - `row-reverse` / `column-reverse`: Inverts the rendering sequence.

### `justify-content`
- **Why we use it**: Aligns and distributes child elements along the flex container's main layout axis.
- **How it works**: Manages remaining free space along the main axis:
  - `center`: Centers items together in the middle.
  - `space-between`: Pushes first child to start, last child to end, and distributes equal space between remaining items (ideal for headers and card actions).
  - `flex-start` / `flex-end`: Packs items toward the beginning or end.

### `align-items`
- **Why we use it**: Vertically centers or aligns child items along the cross axis (perpendicular to the main axis).
- **How it works**: Positions children within their line without needing manual margin calculations:
  - `center`: Vertically centers items along the cross axis (e.g., aligning logo icons with text).
  - `stretch` (default): Stretches children to fill the full container height/width.
  - `flex-start` / `flex-end`: Aligns items to the top or bottom edge.

### `align-self`
- **Why we use it**: Overrides the parent container's `align-items` setting for an individual child item.
- **How it works**: Re-calculates cross-axis alignment for just this specific element, leaving siblings unchanged.

### `align-content`
- **Why we use it**: Controls spacing between multiple wrapped flex lines or grid rows when extra cross-axis space is available.
- **How it works**: Similar to `justify-content`, but operates across multi-line flex rows (e.g., `center`, `space-between`).

### `gap`
- **Why we use it**: Sets uniform spacing between adjacent child items in flex and grid layouts without needing margin hacks or `:last-child` resets.
- **How it works**: Injects equal gutter space between consecutive items both horizontally and vertically.

### `column-gap` & `row-gap`
- **Why we use it**: Independently manages the horizontal space between columns or vertical space between rows.
- **How it works**: Applies gutter spacing strictly along the specified axis.

### `flex-wrap`
- **Why we use it**: Allows items in a flex container to break onto multiple lines when the browser window narrows, ensuring responsive layouts.
- **How it works**: Setting `wrap` breaks overflowing child items onto subsequent rows/columns rather than forcing them to squeeze into an unreadable horizontal line.

### `flex`
- **Why we use it**: Shorthand property to define `flex-grow`, `flex-shrink`, and `flex-basis` simultaneously.
- **How it works**: Dictates how child items expand or shrink proportionally to occupy available container room (e.g., `flex: 1` expands to fill free space).

### `flex-basis`
- **Why we use it**: Sets the default initial size of a flex item before free container space is distributed.
- **How it works**: Serves as the starting width/height along the main axis before `flex-grow` or `flex-shrink` calculations are evaluated.

### `flex-shrink`
- **Why we use it**: Controls whether an item is allowed to compress when space becomes restricted.
- **How it works**: Setting `flex-shrink: 0` prevents crucial elements (like logos, avatar icons, or badges) from collapsing smaller than their original dimensions.

---

## 3. Grid Layout Properties

### `grid-template-columns`
- **Why we use it**: Defines the number of columns and their individual widths in a CSS Grid container.
- **How it works**: Divides container width into track segments. For example:
  - `repeat(auto-fit, minmax(280px, 1fr))`: Creates an auto-responsive layout where cards wrap automatically based on viewport width without requiring media queries.

### `grid-template-rows`
- **Why we use it**: Explicitly defines track heights for rows in a CSS Grid container.
- **How it works**: Allocates vertical space per row using fixed units (`px`), flexible units (`fr`), or content sizing (`auto`).

### `grid-template-areas`
- **Why we use it**: Outlines complex 2D page layouts using an intuitive, visual ASCII-like map of named zones.
- **How it works**: Pairs named zones (e.g., `"header header" "sidebar main"`) with child elements declared via `grid-area`.

### `grid-area`
- **Why we use it**: Attaches a specific HTML element to a named grid region defined in `grid-template-areas`.
- **How it works**: Directly places the element into the named zone coordinates.

### `grid-column`
- **Why we use it**: Allows a single grid child to span across multiple vertical columns.
- **How it works**: Specifies start and end column lines (e.g., `1 / -1` spans the full container width from the first to the last column line).

### `place-items`
- **Why we use it**: Shorthand to center or align items along both axes simultaneously in CSS Grid or Flexbox.
- **How it works**: Sets both `align-items` and `justify-items` at once (`place-items: center` centers items both horizontally and vertically).

---

## 4. Positioning & Stacking

### `position`
- **Why we use it**: Establishes the coordinate positioning model for an element.
- **How it works**: Determines how offset coordinates (`top`, `right`, `bottom`, `left`) and `z-index` place the box:
  - `relative`: Keeps element in normal flow but allows offsetting from its normal position and acts as a coordinate anchor for absolute children.
  - `absolute`: Removes element from normal flow and places it relative to its nearest positioned ancestor.
  - `fixed`: Pins element relative to the browser viewport (ideal for sticky top navigation bars).
  - `sticky`: Acts as normal flow until scrolling reaches a threshold, then locks in place.

### `top`, `bottom`, `left`, `right`
- **Why we use it**: Specifies the exact offset distance from the edges of the reference coordinate frame.
- **How it works**: Shifts the positioned box along the X or Y axis by the declared distance (pixels, percentages, rem).

### `inset`
- **Why we use it**: Modern shorthand setting `top`, `right`, `bottom`, and `left` all at once.
- **How it works**: `inset: 0` pins a positioned element across all four boundaries of its parent container.

### `z-index`
- **Why we use it**: Controls which overlapping element appears in front or behind on the screen.
- **How it works**: Assigns a stack order integer along the imaginary Z-axis perpendicular to the screen. Elements with higher `z-index` values render in front of lower ones within the same stacking context.

### `order`
- **Why we use it**: Changes the visual display order of flex or grid child items without altering the underlying HTML structure.
- **How it works**: The browser renders items in ascending numeric sequence (e.g., `order: -1` moves an item to the front).

---

## 5. Dimensions & Box Sizing

### `box-sizing`
- **Why we use it**: Prevents layout distortion and unintended horizontal scrollbars when padding or borders are added to elements.
- **How it works**: Setting `border-box` forces the browser to absorb padding and border *inside* the declared `width` and `height`, maintaining predictable box dimensions.

### `width` & `height`
- **Why we use it**: Defines the explicit horizontal width and vertical height of an element.
- **How it works**: Sets the dimensions of the box model along the inline and block axes.

### `max-width` & `max-height`
- **Why we use it**: Caps the maximum size of containers, preventing elements from stretching excessively on large screens or becoming unmanageably tall.
- **How it works**: Establishes a ceiling value. If content or screen is smaller, the element shrinks; if larger, it remains clamped at the maximum value.

### `min-width` & `min-height`
- **Why we use it**: Guarantees that an element maintains a minimum size even when content is brief or screen space is restricted.
- **How it works**: Sets a hard floor below which flexbox, grid, or window resizing cannot compress the element.

---

## 6. Spacing (Margins & Padding)

### `padding`, `padding-top`, `padding-bottom`, `padding-left`, `padding-right`
- **Why we use it**: Creates internal breathing room between the element's content and its border. Makes buttons, inputs, and cards comfortable to view and interact with.
- **How it works**: Expands the inner box area around the content. The element's background color fills through the padding area.

### `margin`, `margin-top`, `margin-bottom`, `margin-left`, `margin-right`
- **Why we use it**: Creates outer spacing around the element to separate it cleanly from neighboring elements.
- **How it works**: Injects transparent gutter space outside the border. `margin: auto` absorbs remaining horizontal space to center block elements.

---

## 7. Borders & Rounded Corners

### `border`, `border-top`, `border-bottom`, `border-left`, `border-right`
- **Why we use it**: Draws perimeter boundaries around cards, inputs, and buttons, or creates dividing lines between sections.
- **How it works**: Renders a stroke line around the specified edge(s) using width, style (solid, dashed), and color.

### `border-color`, `border-top-color`, `border-bottom-color`, `border-left-color`
- **Why we use it**: Customizes or dynamically updates the border stroke color (e.g., on `:hover` or `:focus`) without altering border thickness.
- **How it works**: Repaints the border stroke with the chosen theme color.

### `border-radius`, `border-top-left-radius`, `border-top-right-radius`, `border-bottom-right-radius`
- **Why we use it**: Curves sharp box corners to produce soft, modern, and friendly UI components (buttons, badges, cards, avatars).
- **How it works**: Clips outer corners and internal backgrounds using circular or elliptical arcs of the designated radius (e.g., `10px` or `50%` for circular avatars).

### `border-collapse`
- **Why we use it**: Merges adjacent table cell borders into a single clean line for medical test reports and inventory lists.
- **How it works**: Setting `collapse` eliminates double borders and gaps between adjacent `<td>` and `<th>` elements.

---

## 8. Backgrounds & Surface Effects

### `background`
- **Why we use it**: Convenient shorthand to declare background color, image, position, repeat, and attachment in one concise line.
- **How it works**: Applies multiple background layers sequentially beneath element content and padding.

### `background-color`
- **Why we use it**: Fills the element's background with a solid color to create clear card surfaces, badges, and contrasting themes.
- **How it works**: Paints the designated color across the box model area up to the inner boundary of the border.

### `background-image`
- **Why we use it**: Displays photographic backgrounds, medical icons, or CSS linear/radial gradients.
- **How it works**: Renders decoded image URLs or mathematically computed color gradients as raster planes behind content.

### `background-size`
- **Why we use it**: Resizes background graphics to fit or fill the container across different screen dimensions.
- **How it works**:
  - `cover`: Scales image proportionally to fill the container completely, clipping excess edges.
  - `contain`: Scales image proportionally so the entire graphic is visible without cropping.

### `background-position`
- **Why we use it**: Aligns the focal point of a background image (e.g., `center`, `top left`).
- **How it works**: Sets the starting coordinate origin where the background image begins rendering within the element.

### `background-repeat`
- **Why we use it**: Prevents background photos or textures from repeating across wide displays.
- **How it works**: `no-repeat` instructs the browser to draw the graphic only once.

### `background-attachment`
- **Why we use it**: Locks background images in place while the page scrolls to create depth and parallax effects.
- **How it works**: Setting `fixed` locks image coordinates relative to the browser viewport.

### `box-shadow`
- **Why we use it**: Adds elevation, depth, and soft lighting around cards, modals, and dropdown menus so they visually float above the page surface.
- **How it works**: Casts blurred, offset shadow planes beneath the element box using X-offset, Y-offset, blur radius, spread, and color.

### `backdrop-filter`
- **Why we use it**: Creates modern frosted-glass blur effects behind semi-transparent navigation headers and modal overlays.
- **How it works**: Applies GPU-accelerated graphical filters (such as `blur(10px)`) to the pixels rendered directly behind the element.

### `opacity`
- **Why we use it**: Adjusts overall transparency for disabled buttons, modal backdrops, or subtle secondary text.
- **How it works**: Renders the element and all of its descendants with an alpha transparency factor from 0.0 (completely invisible) to 1.0 (fully opaque).

---

## 9. Typography & Text Styling

### `font-family`
- **Why we use it**: Defines the typeface hierarchy to maintain clean, readable, and professional typography across all operating systems.
- **How it works**: Tells the browser font engine which typeface to load first, automatically falling back to secondary choices if the primary font is missing on the client machine.

### `font-size`
- **Why we use it**: Establishes clear visual hierarchy between page titles (`28px`), section headings, and body copy (`16px`).
- **How it works**: Determines the scale and em-box height of rendered character glyphs.

### `font-weight`
- **Why we use it**: Controls text thickness (boldness) to highlight key labels, button actions, and titles.
- **How it works**: Requests the corresponding numeric font weight variant (e.g., `400` normal, `600` semi-bold, `700`/`800` bold).

### `font-style`
- **Why we use it**: Slants text for subtitles, clinical notes, or medical disclaimers.
- **How it works**: `italic` loads the italic font face variant from the active typeface family.

### `line-height`
- **Why we use it**: Controls vertical spacing between lines of text to ensure comfortable reading without cramped lines.
- **How it works**: Sets baseline-to-baseline distance between consecutive text lines (e.g., `1.5` means 1.5 times the font size).

### `letter-spacing`
- **Why we use it**: Fine-tunes tracking space between text characters to improve legibility on uppercase headings and status badges.
- **How it works**: Expands or contracts horizontal kerning between character glyphs.

### `color`
- **Why we use it**: Sets foreground typography and icon color for high contrast and brand identity.
- **How it works**: Sets the font glyph color and is automatically inherited by child text nodes and SVG icons using `currentColor`.

### `text-align`
- **Why we use it**: Aligns text horizontally within its container (left, center, right, or justified).
- **How it works**: Positions inline text glyphs relative to the containing element's width.

### `text-decoration`
- **Why we use it**: Removes default link underlines or adds custom strikethrough styling for cancelled appointments.
- **How it works**: `none` clears default hyperlink underline strokes; `line-through` draws a line across the center of text glyphs.

### `text-transform`
- **Why we use it**: Standardizes capitalization for badges, buttons, and navigation links.
- **How it works**: Automatically converts character display (e.g., `uppercase` converts all letters to capitals) without modifying underlying HTML text.

### `text-overflow`
- **Why we use it**: Displays an ellipsis (`...`) when a single line of text overflows its available container width.
- **How it works**: Setting `ellipsis` truncates overflowing text with `...` when paired with `white-space: nowrap` and `overflow: hidden`.

### `text-shadow`
- **Why we use it**: Enhances text contrast and legibility when placed over photographic hero backgrounds.
- **How it works**: Renders offset blurred color planes directly behind individual font glyphs.

### `white-space`
- **Why we use it**: Prevents text from breaking onto multiple lines or preserves exact spacing.
- **How it works**: `nowrap` collapses spaces and forces text strictly onto a single continuous horizontal line.

### `word-break` & `overflow-wrap`
- **Why we use it**: Prevents long unbroken words, email addresses, or document URLs from breaking card boundaries.
- **How it works**: `break-word` allows the browser to split overly long strings across lines when they would otherwise cause horizontal overflow.

### `vertical-align`
- **Why we use it**: Aligns inline icons, badges, and table cells evenly with adjacent text baselines.
- **How it works**: `middle` aligns the vertical midpoint of the element with the baseline plus half the x-height of surrounding text.

### `list-style`
- **Why we use it**: Removes default bullet points and numbers from navigation menus and feature lists.
- **How it works**: Setting `none` clears default bullet markers and indents from `<ul>` and `<ol>` tags.

---

## 10. Transforms, Transitions & Animations

### `transform`
- **Why we use it**: Adds interactive micro-animations such as card lift effects (`translateY(-2px)`) and button presses without altering page layout.
- **How it works**: Applies 2D/3D matrix modifications via GPU acceleration, avoiding expensive CPU reflow or layout recalculations.

### `transition`, `transition-duration`, `transition-delay`
- **Why we use it**: Animates CSS property changes smoothly when users hover or click elements instead of abrupt instantaneous snaps.
- **How it works**: Smoothly interpolates numeric values (colors, shadows, positions) over the designated time (e.g., `0.2s ease`).

### `animation-duration` & `animation-iteration-count`
- **Why we use it**: Controls the playback speed and repetition of CSS `@keyframes` animations.
- **How it works**: Specifies total cycle time and loop behavior (`infinite` or fixed count) for animated elements.

---

## 11. Overflow, Scrolling & Snapping

### `overflow`, `overflow-x`, `overflow-y`
- **Why we use it**: Controls how content that exceeds container boundaries is handled.
- **How it works**:
  - `hidden`: Neatly clips any overflowing content.
  - `auto`: Shows scrollbars only when content exceeds available dimensions (e.g., side-scrolling tables on mobile).

### `scroll-behavior`
- **Why we use it**: Replaces abrupt instantaneous page jumps with smooth, animated gliding when clicking internal anchor (`#`) navigation links.
- **How it works**: Setting `smooth` animates viewport scrolling across the page.

### `scroll-margin-top`
- **Why we use it**: Prevents fixed or sticky top navigation bars from covering section titles when jumping to in-page anchors.
- **How it works**: Injects an invisible vertical offset buffer above the target element when calculating the final scroll position.

### `scroll-snap-type` & `scroll-snap-align`
- **Why we use it**: Creates touch-friendly card carousels (e.g., doctor lists, medicine cards) that snap cleanly into place.
- **How it works**: `scroll-snap-type: x mandatory` enforces snapping along the horizontal axis, and `scroll-snap-align: start` aligns card boundaries precisely with the scroll viewport.

### `scrollbar-width` & `scrollbar-color`
- **Why we use it**: Modernizes browser scrollbars to match light and dark platform themes.
- **How it works**: `scrollbar-width: thin` creates sleek modern scrollbars; `scrollbar-color` styles thumb and track colors.

---

## 12. Interactivity, Focus & Pseudo Elements

### `cursor`
- **Why we use it**: Signals to the user whether an element can be clicked, hovered, or is disabled.
- **How it works**: Swaps the desktop mouse pointer graphic (`pointer` for buttons/links, `not-allowed` for disabled inputs, `default` for static text).

### `outline` & `outline-offset`
- **Why we use it**: Provides high-visibility focus indicators for keyboard navigation and accessibility (a11y) without affecting box dimensions.
- **How it works**: Draws a stroke ring outside the border perimeter; `outline-offset` adds breathing room between the border and the focus ring.

### `pointer-events`
- **Why we use it**: Allows mouse clicks and touch events to pass through decorative overlays to interactive elements underneath.
- **How it works**: Setting `none` tells the browser's hit-testing engine to ignore the element for pointer events.

### `content`
- **Why we use it**: Generates decorative markers, icons, or clearfixes using `::before` and `::after` pseudo-elements.
- **How it works**: Injects non-DOM visual blocks or text into the browser's render tree before or after the element's actual content.

### `resize`
- **Why we use it**: Restricts user resizing on multiline `<textarea>` inputs so users do not break surrounding page layouts.
- **How it works**: `vertical` allows users to drag-resize textarea height while locking width to 100%.

### `object-fit` & `object-position`
- **Why we use it**: Ensures uploaded photos (doctors, medicines, lab reports, patient avatars) fit into fixed containers without distortion or stretching.
- **How it works**: `cover` fills the container proportionally (cropping excess); `object-position: top center` keeps faces and key details visible.

---

## 13. CSS Custom Properties (Variables)

### `--*` (e.g., `--primary`, `--card-bg`, `--text`)
- **Why we use it**: Centralizes design tokens (colors, gradients, shadows, borders) in one place for instant global theming and effortless Dark Mode support.
- **How it works**: Declares reusable values that elements retrieve via `var(--variable-name)`. When the root class switches (e.g., adding `.dark` to `<body>`), all elements referencing the variables update dynamically across the entire website.

---

## 14. Alphabetical Quick Index

| Property | Primary Purpose (Why) | Browser Mechanism (How) |
| :--- | :--- | :--- |
| `align-content` | Space multi-line flex/grid rows | Distributes space along cross axis between wrapped lines |
| `align-items` | Align children along cross axis | Vertically aligns items (center, stretch, flex-start) |
| `align-self` | Override alignment on individual child | Re-calculates cross-axis alignment for single item |
| `animation-duration` | Control animation speed | Sets time taken for keyframes cycle from 0% to 100% |
| `animation-iteration-count` | Control animation repetition | Determines loop count (number or infinite) |
| `backdrop-filter` | Frosted-glass blur effect | GPU-filters pixels underneath semi-transparent element |
| `background` | Shorthand background config | Combines color, image, position, repeat, attachment |
| `background-attachment` | Parallax stationary background | Locks image coordinates relative to viewport |
| `background-color` | Solid surface color | Fills background box model area up to inner border |
| `background-image` | Photo backdrops & gradients | Paints decoded image or gradient behind content |
| `background-position` | Align background focal point | Sets starting X/Y origin coordinates |
| `background-repeat` | Prevent pattern tiling | Renders graphic once without horizontal/vertical repeat |
| `background-size` | Scale background image | `cover` fills preserving ratio; `contain` fits fully |
| `border` | Perimeter boundary stroke | Draws boundary separating element from neighbors |
| `border-bottom` | Bottom border line / tab underline | Draws border line strictly on bottom edge |
| `border-collapse` | Merge table cell borders | Eliminates double borders and gaps between cells |
| `border-radius` | Soften sharp rectangular corners | Clips corners with circular or elliptical arcs |
| `bottom` | Vertical offset from bottom edge | Positions element along Y-axis from bottom reference |
| `box-shadow` | Elevation and depth lighting | Casts blurred offset shadow planes beneath box |
| `box-sizing` | Predictable box dimensions | `border-box` absorbs padding/border into width/height |
| `color` | Typography & icon color | Sets font glyph color; inherits to children & SVGs |
| `column-gap` | Horizontal column spacing | Injects uniform gutters between adjacent columns |
| `content` | Generate pseudo-element content | Injects visual text/blocks into render tree |
| `cursor` | Interactive pointer signal | Changes desktop mouse cursor (pointer, not-allowed) |
| `display` | Layout formatting context | Activates flex, grid, block, or hides with none |
| `flex` | Shorthand flex item sizing | Controls grow, shrink, and basis simultaneously |
| `flex-direction` | Set main layout flow axis | `row` organizes horizontally; `column` stacks vertically |
| `flex-shrink` | Prevent item collapse | Value 0 prevents items collapsing when space is tight |
| `flex-wrap` | Responsive multi-line flow | Breaks overflow items onto new rows on small screens |
| `font-family` | Typeface hierarchy | Sets font fallbacks across devices |
| `font-size` | Text scale & visual hierarchy | Sets glyph scale and em-box height |
| `font-weight` | Text thickness / boldness | Sets numeric font weight (400 normal, 700 bold) |
| `gap` | Space flex/grid children | Injects uniform gutters without margin calculations |
| `grid-column` | Span multiple grid tracks | Sets starting and ending column track lines |
| `grid-template-columns` | Define grid column count/widths | Divides container into responsive column tracks |
| `height` | Vertical box height | Fixes block-axis dimension |
| `inset` | Shorthand 4-edge positioning | `inset: 0` pins element across all 4 edges |
| `justify-content` | Distribute space along main axis | Centers, spaces between, or packs items |
| `left` | Horizontal offset from left edge | Positions element along X-axis from left boundary |
| `letter-spacing` | Kerning between characters | Expands or contracts space between glyphs |
| `line-height` | Vertical line spacing | Sets baseline-to-baseline distance for readability |
| `list-style` | Remove list bullet points | `none` removes default bullet marks and indentations |
| `margin` | External spacing around element | Pushes surrounding elements away |
| `max-width` | Responsive width ceiling | Prevents container from stretching too wide |
| `min-height` | Minimum vertical height floor | Guarantees container is at least a specified height |
| `object-fit` | Image aspect ratio fit | `cover` fills frame proportionally without stretching |
| `opacity` | Visual transparency | Renders element with alpha factor from 0.0 to 1.0 |
| `order` | Visual child reordering | Arranges items by ascending numeric sequence |
| `outline` | Accessible focus indicator | Draws stroke ring around element without reflow |
| `overflow` | Manage overflowing content | `hidden` clips excess; `auto` adds scrollbars |
| `padding` | Internal breathing room | Expands inner area between content and border |
| `pointer-events` | Click-through transparency | `none` ignores mouse clicks, targeting elements below |
| `position` | Positioning coordinate scheme | Sets relative, absolute, fixed, or sticky context |
| `scroll-behavior` | Smooth anchor scrolling | `smooth` animates viewport gliding to target |
| `scroll-snap-type` | Carousel snap behavior | Enforces mandatory snapping on scrollable carousels |
| `text-align` | Horizontal text alignment | Aligns inline text (left, center, right) |
| `text-decoration` | Remove or style underlines | `none` clears default link underlines |
| `text-overflow` | Truncate single-line text | `ellipsis` renders ... on overflowing text |
| `text-transform` | Standardize capitalization | Automatically applies uppercase or capitalize |
| `top` | Vertical offset from top edge | Positions element along Y-axis from top boundary |
| `transform` | 2D/3D GPU animation | Translates, scales, or rotates without triggering reflow |
| `transition` | Smooth state animations | Interpolates values gradually over specified duration |
| `vertical-align` | Vertical baseline alignment | Aligns icons and table cells with text baseline |
| `white-space` | Single-line text wrap control | `nowrap` keeps text strictly on a single continuous line |
| `width` | Horizontal box width | Defines inline-axis dimension |
| `z-index` | Stacking order of layers | Higher numbers render in front of lower numbers |
