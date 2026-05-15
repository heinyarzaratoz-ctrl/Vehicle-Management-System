## Summary

Describe the change and the user/business outcome.

## Review Checklist

- [ ] Business rules are documented where code alone does not explain the intent.
- [ ] Transaction boundaries, retries, cache rules, websocket event rules, and concurrency controls include comments where applicable.
- [ ] Integration mappings document field ownership, units, timezone assumptions, enum translation, and idempotency where applicable.
- [ ] Critical service-layer workflows include docstrings.
- [ ] TODO comments use `TODO(VMS-123, owner: team): ...`.
- [ ] Obvious comments were removed or replaced with expressive names.
- [ ] Comments were updated with any behavior changes.
- [ ] Large architectural decisions have an ADR or a clear existing ADR reference.

## Testing

List commands run and important manual checks.

