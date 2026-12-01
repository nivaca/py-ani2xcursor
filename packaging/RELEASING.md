# Releasing py-ani2xcursor

1. Set the new version in `ani2xcursor.py` (`__version__`) and in the
   spec, with a changelog entry:

   ```bash
   rpmdev-bumpspec -n 1.3.0 -c "What changed" \
       -u "Nicolas Vaughan <nicolasvaughan@proton.me>" packaging/py-ani2xcursor.spec
   ```

   and add a section `## 1.3.0` to `CHANGELOG.md` and `CHANGELOG_es.md`
   (its text becomes the notes of the release). `tests/test_packaging.py`
   fails while the versions differ.

2. Commit, then publish:

   ```bash
   python3 tools/release.py
   ```

   It runs the tests; builds the signed RPM (`packaging/build-rpm.sh
   --sign`), which is checked with `rpmkeys -K` in a database of its own
   that holds only the published key; makes the source `.tar.gz` and `.zip`
   with `git archive`; signs every file (`FILE.asc`) and `SHA256SUMS`, and
   checks each signature with `gpg --verify` in a temporary `GNUPGHOME`
   holding only the published key (`tools/sign_release.py`); tags
   `vVERSION`, signed, and checks the tag (`git tag --verify`); pushes
   `main` and the tag to GitHub (`origin`) and Codeberg (`codeberg`); and
   makes the release on both, with the files, their signatures,
   `SHA256SUMS` and the public key. Codeberg is reached through its API
   (`tools/codeberg.py`), never `tea`. `--dry-run` only shows the steps.

   Everything is made in `build/release/`, which is deleted at the end;
   `dist/` keeps only the newest `.rpm`, `.tar.gz` and `.zip`.

## What it needs

```bash
sudo dnf install rpm-build rpm-sign rpmdevtools python3-pillow gh
```

## The signing key

Everything is signed with `81870643CA221AF90C30554EBE6832CD35994948`
(Nicolas Vaughan, RPM signing), the key of the author's other projects.
`packaging/build-rpm.sh` and `tools/release.py` pin it. Its public key is
`packaging/RPM-GPG-KEY-py-ani2xcursor`, published with every release.
gpg must have the passphrase cached when the release runs unattended
(`echo test | gpg --clearsign -u 81870643CA221AF90C30554EBE6832CD35994948 > /dev/null`).
