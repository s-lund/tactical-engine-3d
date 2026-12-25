# Preserve published Git-byte authority in a successor packet

The draft successor's parent procedure hash referred to published Git bytes while
the checkout used CRLF. Its label did not make that distinction explicit. Review
also found an unnecessary `push -u` and mojibake introduced into contract prose.
The fix records the published Git hash input explicitly, uses a plain branch push
and ASCII contract phrasing. Each draft is retained separately; historical packet
bytes are never refreshed. Exact source copies come directly from approved Git
objects, with both raw and LF metadata, rather than a newline-normalized recopy.

Independent review: `/root/g2_v3_contract_review`; promotion and separate review:
`/root`. These were source-publication defects, not gameplay failures.
