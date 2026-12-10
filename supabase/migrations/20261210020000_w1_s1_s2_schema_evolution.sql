-- Ordered additive migration used to verify schema evolution.
alter table w1_test.idempotency_records
    add column if not exists result_state text not null default 'accepted';

alter table w1_test.idempotency_records
    add constraint idempotency_records_result_state_check
    check (result_state in ('accepted', 'rejected'))
    not valid;

alter table w1_test.idempotency_records
    validate constraint idempotency_records_result_state_check;
