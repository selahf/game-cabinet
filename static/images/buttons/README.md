# Primary button shapes

SVG silhouettes used as CSS masks on `.btn-primary`.

Brass color, hover, and active states come from CSS — not from the SVG fill.

| Resource | Path |
| --- | --- |
| Live preview | `/design/buttons/` |
| Theme tokens & classes | `static/css/theme.css` |
| Preview template | `templates/design/button_shapes.html` |

### Button roles

| Class | Look | How shape is made |
| --- | --- | --- |
| `btn btn-primary` | Antique brass | SVG mask (`button1`–`button5` below) |
| `btn btn-secondary` | Mahogany fill | CSS `clip-path` polygon |
| `btn btn-outline-secondary` | Mahogany ring + mahogany label | Outer hex + **parallel** inner hex (same box) |

```html
<a class="btn btn-primary btn-shape-button1">Primary</a>
<a class="btn btn-secondary">Secondary</a>
<a class="btn btn-outline-secondary">Outline secondary</a>
```

- **Solid secondary:** mahogany fill, antique-ivory text, `--btn-poly-clip`.
- **Outline secondary:** `::before` uses `--btn-poly-clip`; `::after` uses `--btn-poly-clip-inner` (true parallel inset on the **same** box — not the same poly on a smaller box). Ring thickness: `--btn-outline-width` (default `2.5px`). Knockout fill: `--btn-outline-fill` (match page bg if not white). Hover hides the knockout.

---

## Current primary shapes

| File | CSS class | Default? | Tip padding (`--btn-tip-x` / `y`) | Default scale (`x` / `y`) | Notes |
| --- | --- | --- | --- | --- | --- |
| `button1.svg` | `btn-shape-button1` | **Yes** | `4%` / `8%` | `1` / `1` | Ornate multi-lobe plaque |
| `button2.svg` | `btn-shape-button2` | No | `10%` / `8%` | `1` / `1` | Banner / end-cap style |
| `button3.svg` | `btn-shape-button3` | No | `8%` / `8%` | `1` / `1` | Stepped / block ends |
| `button4.svg` | `btn-shape-button4` | No | `8%` / `8%` | `1` / `1` | Notch / bracket ends |
| `button5.svg` | `btn-shape-button5` | No | `8%` / `8%` | `1` / `1` | Curved ornamental ends |

**Site default** is set on `.btn-primary` in `theme.css`:

```css
--btn-shape: url("../images/buttons/button1.svg");
--btn-tip-x: 4%;
--btn-tip-y: 8%;
--btn-shape-scale-x: 1;
--btn-shape-scale-y: 1;
```

Shape classes override `--btn-shape` and tip padding (and may override scale if you set it there).

---

## Choosing a shape

**Site-wide** — change `--btn-shape` (and optional tips/scale) on `.btn-primary`.

**One control** — add a shape class next to `btn btn-primary`:

```html
<!-- Site default (currently button1) -->
<a href="/login/" class="btn btn-primary">Log In</a>

<!-- Explicit -->
<a href="/login/" class="btn btn-primary btn-shape-button1">Log In</a>
<a href="/signup/" class="btn btn-primary btn-shape-button2">Sign Up</a>
<button type="submit" class="btn btn-primary btn-shape-button5">Save</button>
```

### Side-by-side comparison

```html
<p>
  <a href="#" class="btn btn-primary btn-shape-button1">button1</a>
  <a href="#" class="btn btn-primary btn-shape-button2">button2</a>
  <a href="#" class="btn btn-primary btn-shape-button3">button3</a>
  <a href="#" class="btn btn-primary btn-shape-button4">button4</a>
  <a href="#" class="btn btn-primary btn-shape-button5">button5</a>
</p>
```

---

## Tip padding

Keeps the label in the solid middle of the silhouette (away from pointed ends).

| Token | Axis | Role |
| --- | --- | --- |
| `--btn-tip-x` | horizontal | Left/right padding |
| `--btn-tip-y` | vertical | Top/bottom padding |

Percentages scale with the button width. Raise them if text clips into the tips.

---

## Shape scale (thinner / thicker)

Independent X/Y scaling of the **brass silhouette only** (label box stays the same).

| Token | CSS effect | Default |
| --- | --- | --- |
| `--btn-shape-scale-x` | `scaleX(...)` on `::before` | `1` |
| `--btn-shape-scale-y` | `scaleY(...)` on `::before` | `1` |

```css
/* Half as wide, twice as tall — site-wide */
.btn-primary {
    --btn-shape-scale-x: 0.5;
    --btn-shape-scale-y: 2;
}

/* Thinner button2 only */
.btn-shape-button2 {
    --btn-shape-scale-y: 0.75;
}
```

**Preview helpers** (also in `theme.css`, used on `/design/buttons/`):

| Class | scale-x | scale-y |
| --- | --- | --- |
| `btn-scale-wide` | `1.35` | `0.65` |
| `btn-scale-tall` | `0.55` | `1.6` |

```html
<a class="btn btn-primary btn-shape-button1 btn-scale-wide">Wide</a>
<a class="btn btn-primary btn-shape-button1 btn-scale-tall">Tall</a>
```

- **&lt; 1** shrinks that axis  
- **&gt; 1** grows that axis (can extend past the text box)  
- Re-tune tip padding if the label clips after scaling  

---

## How to add a shape

1. Export a **horizontal** silhouette (buttons are wide).
2. **Black fill** (`#000`) only — no brass/stroke colors in the file.
3. Tight `viewBox` (minimal empty margin).
4. Save as `static/images/buttons/<name>.svg` (lowercase, hyphenated).
5. Register in `static/css/theme.css`:

```css
.btn-shape-button6 {
    --btn-shape: url("../images/buttons/button6.svg");
    --btn-tip-x: 10%;
    --btn-tip-y: 8%;
    /* optional: --btn-shape-scale-x / --btn-shape-scale-y */
}
```

6. Tune tip padding (and scale if needed).
7. Add a row to `/design/buttons/` → `templates/design/button_shapes.html`.
8. Add a row to **Current shapes** above.

---

## Do not

- Bake final brass colors into the SVG (CSS owns color).
- Use huge auto-traced multi-path exports if a simple silhouette works.
- Hardcode `mask-image` on one-off rules — use `--btn-shape` / `btn-shape-*`.
- Expect scale to change the text box size — it only transforms the shape layer.
