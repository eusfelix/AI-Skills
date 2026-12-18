# Form interactions

Inspect labels and DOM first; use a selector that matches exactly one intended control. For text inputs or textareas:

```javascript
(() => {
  const fields = document.querySelectorAll('input[name="company"]');
  if (fields.length !== 1) throw new Error('Expected exactly one company field');
  const el = fields[0];
  if (el.disabled || el.readOnly) throw new Error('Field is not editable');
  const prototype = el.tagName === 'TEXTAREA'
    ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  Object.getOwnPropertyDescriptor(prototype, 'value').set.call(el, 'Example SRL');
  el.dispatchEvent(new Event('input', { bubbles: true }));
  el.dispatchEvent(new Event('change', { bubbles: true }));
  return { value: el.value, valid: el.checkValidity(), message: el.validationMessage };
})()
```

For a select, verify the option exists, use `HTMLSelectElement.prototype`'s value setter and dispatch `input`/`change`. For a checkbox/radio, inspect `checked` and click only if its state differs from the requested state. Clicking blindly twice undoes the change. Contenteditable and custom widgets need their own observed UI interaction; a value setter is not universal.

Do not dismiss consent dialogs by clicking a guessed “accept” selector. Inspect the choices and use the user's stated preference. If a meaningful privacy choice blocks the task and no preference exists, ask. A screenshot can reveal an overlay invisible in extracted text.

Read back fields after mutation, then inspect application feedback (enabled buttons, totals, errors, saved state). A DOM value alone does not prove the application accepted it. Before a permitted submission, verify destination, recipient/item, amount and key values relevant to that action. After submission, inspect its confirmation or error before reporting completion.
