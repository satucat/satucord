-- Satucord perk: every server is boost level 3 (14 boosts, the 2021 threshold) with the level 3
-- features, for new servers and existing ones. Spacebar rewrites guild rows on update, so the
-- trigger pins the values on every insert/update.
-- Apply: docker compose exec -T db psql -U spacebar -d spacebar < boost-level3.sql

CREATE OR REPLACE FUNCTION satu_boost_level3() RETURNS trigger AS $$
DECLARE f text;
BEGIN
    NEW.premium_tier := 3;
    NEW.premium_subscription_count := GREATEST(COALESCE(NEW.premium_subscription_count, 0), 14);
    IF NEW.features IS NULL THEN NEW.features := '{}'; END IF;
    FOREACH f IN ARRAY ARRAY['ANIMATED_ICON', 'BANNER', 'INVITE_SPLASH', 'VANITY_URL'] LOOP
        IF NOT (f = ANY (NEW.features)) THEN NEW.features := array_append(NEW.features, f); END IF;
    END LOOP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS satu_boost_level3 ON guilds;
CREATE TRIGGER satu_boost_level3 BEFORE INSERT OR UPDATE ON guilds
    FOR EACH ROW EXECUTE FUNCTION satu_boost_level3();

-- existing servers (the trigger fills everything in)
UPDATE guilds SET premium_tier = 3;
