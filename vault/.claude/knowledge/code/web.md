# HTML/CSS checklist

## Reference

MDN (https://developer.mozilla.org/) for elements, attributes and properties; the W3C validator (https://validator.w3.org/) for markup. Cite the MDN page. For course pages (Informatica Aplicata), keep to the elements and properties the lab uses. How a page should look and behave: `.claude/knowledge/ui-design.md`.

## Check

Take a screenshot at desktop and at phone width with headless Chrome on an empty profile, and read both pictures:

```bash
google-chrome --headless=new --user-data-dir=<scratchpad>/<task>/profile --window-size=1280,900 --screenshot=<scratchpad>/<task>/page.png file:///<path>/page.html
```

Console errors that were not read are reported as untested. No HTML or CSS linter is installed here; check unclosed or misnested tags by reading, and validate with the W3C validator when the owner allows uploading the page.

## Critical

- **XSS:** user input inserted as HTML (`innerHTML`, template output without escaping). Use `textContent` or escape it.
- Forms that change state without CSRF protection (server side), or with validation only in the browser: client-side checks are convenience, the server must validate again.
- Third-party scripts from a CDN without `integrity` (SRI) when the page handles anything sensitive.

## Warnings

- `<img>` without `alt`. `alt` is the text that replaces the image; `alt=""` marks the image as decoration, which non-visual browsers may skip.
- Missing `<!DOCTYPE html>`, `<html lang>`, `<meta charset>` or the viewport `<meta>` for mobile layout.
- `<div>` stacks where a semantic element exists (`header`, `nav`, `main`, `section`, `article`, `footer`, `button`); a clickable `div` instead of `<button>` or `<a>`.
- Heading levels skipped (`h1` then `h3`); form inputs without a `<label>`.
- Duplicate `id` values; unclosed or misnested tags.

## Suggestions

- Repeated colors, fonts and spacing as CSS custom properties on `:root`, not hardcoded each time.
- Animate `transform` and `opacity`, not `width`, `height`, `top`, `left`, `margin`: those trigger layout on every frame.
- Inline `style=""` attributes and `!important` where a class would do.
- Class names in kebab-case; styles in a stylesheet, not repeated per element.

## Known bad patterns

```html
<div onclick="send()">Send</div>                 <!-- BAD: no keyboard, no role -->
<button type="button" onclick="send()">Send</button>  <!-- GOOD -->
```
