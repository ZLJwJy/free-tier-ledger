# Contributing

Thanks for helping keep free-tier lists honest.

- Bug reports: include the ledger item (redact anything private) and the
  exact command you ran.
- Features: this tool stays zero-dependency and offline on purpose.
  Proposals that need network calls or accounts will probably be declined;
  proposals that catch new ways a "free resource" silently stops being
  real are very welcome.
- Before opening a PR, run the tests:

```sh
python -m unittest discover -s tests -v
```
