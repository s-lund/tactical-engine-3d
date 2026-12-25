# Finish manual-save migration before publishing the branch

Loading the earned BM23 save in the authored development build was refused
when the new district lacked its retained Web approach consumer. The named
save and all original campaign payloads matched the preserved source. The
disposable SQLite store had one extra campaign row because the API published
the fork before joining its districts.

Manual load now validates any allowed upgrades and joins against its isolated
replay store. That store applies the same migration ownership and package-pin
checks as SQLite. The API projects the final branch before creating its single
durable row. The existing standalone loader still returns a session with the
saved package pins, and interrupted combat keeps its replay behavior.

The new API regression forces a join refusal, checks that the store has no new
row and retries the same original save successfully. The focused store, manual
save, district save and undercastle persistence suites passed all 72 cases in
148.17 seconds. An earlier run exposed two standalone callers that needed the
existing loader signature preserved. The successful run includes both callers.
Full botanical restart and earned level-five play remain open. Actions is waived.
