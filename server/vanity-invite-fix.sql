-- Spacebar creates vanity invites with no inviter, then GET /invites/<vanity> crashes
-- (null.toPartialUser -> HTTP 500, shown as "invalid invite"). Give them the server owner.
-- Apply: docker compose exec -T db psql -U spacebar -d spacebar < vanity-invite-fix.sql

CREATE OR REPLACE FUNCTION satu_vanity_inviter() RETURNS trigger AS $$
BEGIN
    IF NEW.vanity_url AND NEW.inviter_id IS NULL THEN
        SELECT owner_id INTO NEW.inviter_id FROM guilds WHERE id = NEW.guild_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS satu_vanity_inviter ON invites;
CREATE TRIGGER satu_vanity_inviter BEFORE INSERT OR UPDATE ON invites
    FOR EACH ROW EXECUTE FUNCTION satu_vanity_inviter();

UPDATE invites SET inviter_id = NULL WHERE vanity_url AND inviter_id IS NULL;  -- fires the trigger
