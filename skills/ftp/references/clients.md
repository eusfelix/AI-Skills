# Choose a portable client

Use existing approved tools. Check the installed version, supported protocols and help before choosing options. On Windows call curl.exe to avoid shell aliases. On Linux and macOS use curl. Use quoted full paths and a private staging directory. Require a supported trust store and a verified server name. Avoid exposing transcripts containing credentials, names or private content.

## FileZilla or a comparable GUI

Select the exact protocol and encryption policy in the site profile. Choose interactive credentials or the approved vault. Verify the TLS certificate or SSH host key against authoritative information. Check both panes, the actual initial remote path and transfer direction. Select binary transfers for byte preservation. Set collision behavior to ask or skip. Compare listings before queuing. Review successful, failed and pending transfers separately. Test one small item before a large queue.

## curl examples

Use only with permission for the operation. These use reserved example addresses. The first flag disables implicit curl configuration. In an interactive terminal a username alone prompts for the password. For unattended clients use existing protected credential integration. If unavailable, stop before login and explain the limitation.

```text
curl -q --version
curl -q --ssl-reqd --ftp-pasv --connect-timeout 15 --max-time 60 --user "ACCOUNT" --list-only "ftp://files.example/staging/"
curl -q --ftp-pasv --connect-timeout 15 --max-time 60 --user "ACCOUNT" --list-only "ftps://files.example:990/staging/"
```

The first listing requires explicit TLS. The second uses implicit TLS. Listing names does not establish a complete recursive inventory. A single slash in curl FTP URLs starts relative to the login directory. Encode URL path segments correctly and disable URL globbing for literal paths. Avoid double decoding.

For an approved explicit FTPS download choose a previously absent local destination. The upload example requires a private remote directory with a fresh name reserved for this operation. curl can replace existing files.

```text
curl -q --globoff --ssl-reqd --ftp-pasv --user "ACCOUNT" --output "NEW_LOCAL.part" "ftp://files.example/staging/release.zip"
curl -q --globoff --ssl-reqd --ftp-pasv --user "ACCOUNT" --upload-file "LOCAL.zip" "ftp://files.example/staging/UNIQUE_ID.part"
```

For a public anonymous listing on an explicitly approved classic FTP endpoint, use `curl -q --ftp-pasv --list-only "ftp://public.example/pub/"`. Do not reuse this form for authenticated private transfers. Consult the [curl manual](https://curl.se/docs/manpage.html) for feature availability.

## Efficiency without lost data

- Prefer one persistent session or a bounded queue over a new login for each small file. Start with one worker. Increase only within provider limits while measuring completed bytes per second, errors and impact. Back off on throttling. Avoid competing writers to one path.
- Use MLSD facts if available. Cache a listing for a stable batch, then refresh affected paths. Avoid a separate metadata request per item when the listing provides it. Check hidden files separately. Timestamp precision and timezone differences make timestamp-only sync unsafe.
- For many small files a trusted archive may help only when the destination provides an authorized extraction method, enough workspace and path validation. FTP alone cannot unpack archives. Avoid staging executable or sensitive archives under a public URL.
- Use a hash supplied by a trusted source or compare with a verified binary readback. For a local file use Get-FileHash with SHA256 on PowerShell, sha256sum on Linux or shasum -a 256 on macOS. Hash support varies between FTP servers.
- For Python explicit FTPS use a validating SSL context and [FTP_TLS](https://docs.python.org/3/library/ftplib.html#ftplib.FTP_TLS) with prot_p for the data connection. Use binary transfer methods and timeouts. Avoid shared control connections across simultaneous transfers.
