# Official brand assets

The Noevanta mark is supplied by the product owner. The application does not
invent a replacement identity.

Source artwork in this folder:

- `noevanta-logo.jpeg` — master seal.
- `noevanta logo 2.jpeg` — square seal variant.

The active UI component is `frontend/src/components/NoevantaLogo.jsx`: a
transparent SVG rendering with `full` (N + broken ring + curved wordmark and
tagline) and `icon` (N + broken ring) variants. It uses `currentColor`, so it is
legible on both light and dark surfaces without an image background box.

Keep the SVG geometry and wording faithful to the supplied artwork. Any change
to the mark must be reconciled against these masters. `frontend/public/favicon.svg`
remains a provisional monogram until an official favicon export is supplied.
