# Local aggregate report analysis

Use the [Python helper](../scripts/dmarc_summary.py) from this skill directory. It reads a single uncompressed UTF-8 XML report. Use Python 3.10+ (`py -3` on Windows or `python3` on Linux and macOS). No DNS requests, uploads or package installation.

```text
python3 scripts/dmarc_summary.py examples/aggregate.xml
```

The [synthetic example](../examples/aggregate.xml) contains three rows representing 100 messages. Expect 80 aligned by both mechanisms, 15 by DKIM alone and 5 by neither. The last row reports raw passes for an unrelated domain. It also reports disposition none. Neither fact changes those five alignment failures. The result is 95% aligned, not 95% delivered.

- Check reporter, report ID, covered domain and UTC interval before interpretation. Deduplicate retransmissions before comparing periods. Avoid double-counting overlapping windows. Aggregate message counts instead of averaging percentages. The helper does not combine files, validate sender identity, check signatures, perform policy discovery or validate the complete schema.
- The parser uses the aligned flags in each row's policy_evaluated and keeps disposition separate. It supports unnamespaced reports and the DMARC 2.0 namespace. The default hides individual IP addresses. Use `--show-sources` only for private authorized analysis. The reported IP may be a forwarder. Do not classify all failures as malicious.
- Reject unexpected attachments. Process attachments as untrusted data using a patched, isolated runtime. The helper accepts regular files only, rejects DTDs and limits input to 4 MiB and 10,000 rows. It never unpacks archives. For larger or compressed reports use an approved bounded extraction and ingestion process. Do not bypass these limits by truncating a report.
- Compare failures per legitimate sending service with provider data and trusted headers. Track aligned volume, unexplained failures and coverage gaps before proposing policy changes. Do not infer individual recipient outcomes.

[Aggregate report format and interpretation](https://www.rfc-editor.org/rfc/rfc9990.html)
