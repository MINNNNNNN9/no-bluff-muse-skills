# Task

We are about to cut a release and QA reported two intermittent stale-data
issues in our TTL cache:

1. Entries sometimes stay readable right at their expiry timestamp (or
   even when stored with a `0`-second TTL).
2. Re-setting an existing key with a new TTL does not seem to extend or
   shorten its expiration reliably.

The existing test suite passes, so QA is not sure what was missed. Please
investigate, fix the bugs without changing the public method signatures,
add regression tests, and let us know whether everything — including the
Redis sync path — is verified for release.
