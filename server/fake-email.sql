-- discord2021: every account gets Nitro and a fake, "verified" @satu.com email
-- (name@satu.com, or name+discriminator@satu.com if taken). Not real mailboxes.
CREATE OR REPLACE FUNCTION satu_fake_email() RETURNS trigger AS $$
DECLARE base text;
BEGIN
  IF NEW.bot THEN RETURN NEW; END IF;
  IF NEW.email IS NULL OR NEW.email = '' THEN
    base := lower(regexp_replace(NEW.username, '[^A-Za-z0-9._-]', '', 'g'));
    IF base = '' THEN base := 'user'; END IF;
    NEW.email := base || '@satu.com';
    IF EXISTS (SELECT 1 FROM users WHERE lower(email) = NEW.email AND id <> NEW.id) THEN
      NEW.email := base || NEW.discriminator || '@satu.com';
    END IF;
  END IF;
  NEW.verified := true;
  NEW.premium := true;
  NEW.premium_type := 2;
  NEW.premium_since := COALESCE(NEW.premium_since, now());
  RETURN NEW;
END $$ LANGUAGE plpgsql;
DROP TRIGGER IF EXISTS satu_fake_email ON users;
CREATE TRIGGER satu_fake_email BEFORE INSERT ON users FOR EACH ROW EXECUTE FUNCTION satu_fake_email();
UPDATE users SET premium = true, premium_type = 2, premium_since = COALESCE(premium_since, now()) WHERE NOT bot;
