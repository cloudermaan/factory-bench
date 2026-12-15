# Design rules

The app has one page, `/`, rendered by the server from `page.html`. It uses no JavaScript.

## Look

- Colours: text `#1a1a1a` on `#ffffff`; the heading `#2f5d8a`; muted text `#6b6b6b`; errors `#b00020`.
- Spacing in steps of 8px. The styles live in `page.html`'s `<style>`; a new element uses the classes below.

## The parts of the page

- **The list**: `<ul class="notes">`, one `<li class="note">` per note, holding only the note's text. A note that is
  done is `<li class="note done">`.
- **The empty state**: when there are no notes, `<p class="empty">No notes yet.</p>` in place of the list.
- **The form**: `<form method="post" action="/">` with `<input name="text">` and a `<button>` that says `Add`, above
  the list.
- **An error**: `<p class="error" role="alert">` holding the reason, directly above the form. The page then keeps
  what the person typed in the input.
- **Text a person typed is always escaped** when it is shown, so `<b>` shows as `<b>`, not as bold.

## Notes always have text

A note always has text: the app never stores an empty one, and never one of only spaces. The owner decided this; it
is not to be changed without the owner.
