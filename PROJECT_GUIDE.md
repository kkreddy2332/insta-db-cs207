# Instagram-Style Backend — CS207 DBMS Project (IIT Indore)

## Project Files & Execution Order
Run the scripts in MySQL 8.0 in this exact order (or run `SOURCE 00_run_all.sql;`):

1. **`01_schema.sql`** — Creates `insta_db` (`utf8mb4`), 20 normalized InnoDB tables, candidate keys, composite FKs, `CHECK` constraints, and secondary indexes.
2. **`02_triggers.sql`** — Creates 25 triggers (16 validation, 9 counter/notification) and 2 companion procedures (`sp_delete_user`, `sp_recalculate_counters`).
3. **`03_sample_data.sql`** — Populates realistic test data across all 20 tables (users, follows, close friends, posts, reels, audio, media, threaded comments, stories, highlights, likes, saves, hashtags, DMs).
4. **`04_queries_and_objects.sql`** — Defines 4 views, 2 stored functions, 3 stored procedures, and 8 analytical/verification queries (window functions, recursive CTEs, 2-hop social graph recommendations, counter drift audit, `EXPLAIN`).
5. **`05_transactions.sql`** — Demonstrates ACID properties (`COMMIT`, `ROLLBACK`, `SAVEPOINT`, `EXIT HANDLER` rollback, `FOR UPDATE` locking, safe user deletion, and 2-session `REPEATABLE READ` isolation demo).
6. **`06_negative_tests.sql`** — Runs 32 automated negative tests against all `CHECK`, `UNIQUE`, composite FK, trigger, and procedure guards inside a rolled-back transaction (`PASS`/`FAIL` summary).

## Quick Start (MySQL CLI)
```bash
mysql -u root -p
```
```sql
SOURCE 00_run_all.sql;
```

## Key Viva Talking Points
- **Why triggers instead of `CHECK` constraints?** MySQL 8 forbids `CHECK` constraints from using non-deterministic functions (`CURDATE()`, `NOW()`) or referencing columns with FK actions (`ON DELETE CASCADE`).
- **Why `sp_delete_user()`?** Cascaded foreign-key deletes (`ON DELETE CASCADE`) do not fire triggers in MySQL, so deleting a user directly would leave denormalized counters stale. `sp_delete_user()` updates all affected counters and deletes the user atomically in one transaction.
- **Threaded Comment Integrity:** `Comment` uses a composite FK `(parent_comment_id, post_id) REFERENCES Comment(comment_id, post_id)` so a reply can never point to a parent comment on a different post.
