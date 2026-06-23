-- Seed ~30 nights of synthetic sleep sessions for one existing user.
-- Target: PostgreSQL (Supabase). Tables: "user", sleepsession, sleepgoal (Alembic schema).
--
-- Usage:
--   1) Replace :target_email below (single place).
--   2) Run in Supabase SQL Editor or: psql "$DATABASE_URL" -f scripts/seed_test_sleep_month.sql
--
-- Idempotent for this seed: deletes prior rows where notes start with '[seed-test-month]'.
-- Does NOT create a user — register/login once in the app first, then run this.

DO $$
DECLARE
  target_email text := 'CHANGE_ME@example.com';  -- <-- put real email here
  uid integer;
  i integer;
  night date;
  t_start timestamp without time zone;
  t_end timestamp without time zone;
  dur_m integer;
BEGIN
  SELECT id INTO uid FROM "user" WHERE email = target_email;
  IF uid IS NULL THEN
    RAISE EXCEPTION 'No user with email %', target_email;
  END IF;

  DELETE FROM sleepsession
  WHERE user_id = uid
    AND notes LIKE '[seed-test-month]%';

  INSERT INTO sleepgoal (user_id, min_hours, max_hours, created_at)
  SELECT uid, 7.0, 9.0, NOW()
  WHERE NOT EXISTS (SELECT 1 FROM sleepgoal WHERE user_id = uid);

  FOR i IN 0..29 LOOP
    night := (CURRENT_DATE - 29) + i;
    t_start := night + TIME '22:10:00' + make_interval(mins => (i * 13) % 80);
    t_end := (night + 1) + TIME '06:25:00' + make_interval(mins => (i * 17) % 50);
    dur_m := GREATEST(1, (EXTRACT(EPOCH FROM (t_end - t_start))::bigint / 60)::integer);

    INSERT INTO sleepsession (user_id, start, "end", quality, notes, duration_minutes)
    VALUES (
      uid,
      t_start,
      t_end,
      2 + (i % 4),
      '[seed-test-month] synthetic night ' || i::text,
      dur_m
    );
  END LOOP;
END $$;
