# Upgrade, migration and rollback

## Establish a baseline

Use dashboard inventory or these scoped examples in a trusted environment. Replace placeholders before use. Verify paths against the web deployment. For multisite include the intended site URL and inspect network-wide activation separately.

```text
wp --path="<root>" core version
wp --path="<root>" --url="<site>" plugin list --fields=name,status,version,update --format=json
wp --path="<root>" --url="<site>" theme list --format=json
wp --path="<root>" --url="<site>" cron event list
wp --path="<root>" core check-update
wp --path="<root>" plugin update <approved-slug> --dry-run
```

Update checks can contact vendors or refresh cached data. A preview cannot exercise installation hooks or database migrations. See [core checks](https://developer.wordpress.org/cli/commands/core/check-update/) and [plugin update options](https://developer.wordpress.org/cli/commands/plugin/update/).

## Build a sequence from compatibility evidence

- For every step record current and proposed build, runtime support, minimum core, dependency versions, data changes, reversible boundary, expected interruption and stop condition. Check premium licenses and package provenance. Preserve custom modifications separately.
- If the new extension requires a newer PHP while the old extension fails on that PHP, look for a supported bridge release. If none exists, rehearse a coordinated replacement in isolation. Never assume a universal update order.
- Use a representative isolated clone. Block outgoing email, webhooks, production payments, indexing and duplicate scheduled workers. Verify a baseline before changing anything. Apply one dependency group, test, then proceed. Rehearse rollback across any schema change.
- For an approved release use the owning deployment tool. WP-CLI examples for individual authorized steps include `wp core update --version=<approved-version>`, `wp plugin update <slug> --version=<approved-version>` and `wp core update-db` when the selected release requires it. Include the verified installation arguments. Use the [network database option](https://developer.wordpress.org/cli/commands/core/update-db/) only for approved network scope. Track each site's outcome and incomplete migrations.
- After an interrupted operation inspect running jobs, deployed files, database version and pending queues before retrying. Do not mix two releases or restore an old database over new customer writes. Record the point after which file rollback alone is unsafe.

## WooCommerce and multisite

Trace shop, cart, checkout, payment callbacks, stock, tax, shipping, account and order visibility. Confirm extension compatibility with the actual order storage mode, scheduled action queue and database upgrade status. Use test payments and controlled email destinations. Reconcile order, payment and stock IDs across the cutover. A provider charge can succeed after a browser timeout. Never replay it from an ambiguous screen. For network changes include mapped domains, per-site tables, shared identities and representative sites with different themes. Check [WooCommerce's update guide](https://woocommerce.com/document/how-to-update-woocommerce/) and [WordPress upgrade guidance](https://developer.wordpress.org/advanced-administration/upgrade/upgrading/).

## Relocate a site

Confirm site address versus core address, constants overriding options, DNS cutover, TLS, redirects, file paths and media. Establish a single writer and a final delta strategy. For data containing serialized values, preview a narrowly scoped [serialization-aware replacement](https://developer.wordpress.org/cli/commands/search-replace/):

```text
wp --path="<clone>" --url="<site>" search-replace "https://old.example" "https://new.example" --skip-columns=guid --dry-run
```

Check table scope, network mappings, escaped URLs, page-builder data and third-party identifiers. Avoid blanket SQL replacement. After approval apply only the reviewed mapping, regenerate derived assets as needed and verify destination links, canonical URLs, media and authentication. Keep the old site protected from new writes until acceptance.
