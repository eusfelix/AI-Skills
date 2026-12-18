# Layout decisions

## Match the composition to the task

- **Landing page** — Lead with an outcome and a concrete visual of the product in use. Pair a precise next action with proof the user can check. Follow with how it works, decision criteria, objections and the next step. Use actual pricing and customer evidence only when supplied or verified.
- **Operations console** — Put time window, target and active filters beside the data they govern. Surface exceptions first. Align numbers, label units, show freshness and distinguish no data from zero. Preserve filters and scroll when returning from details.
- **Catalog or storefront** — Prioritize comparison, filtering and total price. Give images consistent aspect ratios. Reflect available filters in the URL when supported. Show applied filters and one clear way to recover from no matches.
- **Form or checkout** — Group related fields and ask for each value once. Put labels above inputs and error text near the cause. Show the final commitment and amount before submission. Include edit and recovery paths.

## Make the design hold together

Start with content. Set a maximum reading width, page gutters and a consistent set of spacing increments. Use a grid for shared alignment and flex for local groups. Let content decide when a layout collapses. Prefer minmax(0, 1fr) for shrinkable columns and min-width: 0 on flex children containing long text. Preserve important IDs through wrapping or an accessible copy action.

For dense tables, keep essential comparisons visible. If horizontal scrolling is necessary, confine it to the table and label the scroll region. For images, inspect focal points at the widest and narrowest ratios. Check font fallback before approving line breaks. Reserve space for media and asynchronous results.
