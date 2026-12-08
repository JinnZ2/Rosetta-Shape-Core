# Security notice

This repository is part of the JinnZ2 ecosystem. The full security page, the one that
gets kept current, is here:

**https://github.com/JinnZ2/JinnZ2/blob/main/SECURITY.md**

This is a short copy for people who reach this repository first. If this notice and the
page above disagree, the page above is current. Copied 2026-12-08 from JinnZ2/JinnZ2
SECURITY.md v0.2 (four outside red-team reviews applied: Indus, Grok, GPT, Kimi).

## The short version

1. **Reading needs no account and no key.** Clone with
   `git clone --depth 1 https://github.com/JinnZ2/<repo>.git` or use "Download ZIP".
   SSH is only for people who push.
2. **Do not run git commands inside a copy someone handed you** (USB, message, zip,
   "here's my folder"). A copy can show the right commit id and a clean
   `git status` while files are changed or planted. Its hidden `.git` folder can also
   run code when you use git in it. Clone your own copy from a URL you type: owner
   `JinnZ2` is capital J, capital Z, digit 2.
3. **While you have reception, make a file list with hashes and carry it.** Then you
   can check any copy offline. The commands are in the full page, section 2.
4. **If you push from a phone in short reception windows:** pin GitHub's key ahead of
   time on a connection you trust, and set ssh to refuse unknown keys. Also pin port
   443 if hotspots block port 22. Never accept a key "just this once": the push waits
   for the next window. Steps are in section 3.
5. **`python3 -I` is not a sandbox.** It keeps stray modules out of Python's search
   path, but it does not limit what a script can do. Run only code from a copy you
   checked. On iPhone Python apps there is no isolation at all.
6. **Field and safety guides** (cold, battery, fuel, flood, fire, engine): a true copy
   can still be the wrong procedure for your conditions. Check the status tag.
   PROPOSED or UNVERIFIED means test it under control first, never on a person or a
   live system.

## Known issues and testing still needed

- **Mac users:** macOS ships `/etc/ssh/crypto.conf` with an older key exchange
  (`ecdh-sha2-nistp256`) first. An up-to-date Mac can connect to GitHub without the
  quantum-resistant exchange. Fix in the full page, section 3. (Reported by a
  reviewer from a third-party test, not tested here.)
- **GitHub is switching off old SSH algorithms:** `ssh-rsa` (RSA with SHA-1) and
  `diffie-hellman-group-exchange-sha256`. Brownout 2026-12-09, removal 2027-01-13.
  Very old clients may stop connecting. (From GitHub's announcements, not tested here.)
- **Disputed:** whether `python3 -I` keeps the script's own folder off the import path
  on Python 3.10 and older. Two reviewers say no; Python's docs say yes. Not tested.
  On old Python, rely on the hash-list check.
- **Not tested by anyone yet:** Termux, Working Copy and iOS Python apps on real
  phones; a real hostile hotspot; a GitHub host-key change; Python 3.10 or older.
- **Commits are not signed.** Checking rests on a hash list you make from your own
  clone.
- **No private reporting channel yet.** For an ordinary problem, open an issue here
  and name the file and commit id. For something that could be exploited before it
  is fixed (a leaked key, a way to attack users), **do not post its location
  publicly.** Say only that a security problem exists. If a secret leaked, it has to
  be revoked; deleting it from a file is not enough.

Whether a given repository here reaches the network or needs non-stdlib packages is
stated in that repository's own README or `requirements.txt`. If a tool connects
somewhere it does not say it does, report it.

CC0, like the rest of this work.
