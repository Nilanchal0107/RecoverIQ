-- R17-BR6: in a demo-mode lender, an OTP for a phone not on the allow-list shows in the demo inbox (W18) instead of
-- being sent. The plain code is kept only for those challenges, and cleared when the challenge is used (OQ-23).
ALTER TABLE agent_otp_challenge ADD COLUMN demo_otp text;
