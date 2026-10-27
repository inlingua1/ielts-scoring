"""
Train / tune / test split by question_id (CLAUDE.md: all essays for one question go in the same set).

The set is worked out from a hash of the question_id, so:
  - the same question always lands in the same set, on every computer and every run;
  - adding new books later never moves an existing question to another set.
About 70% train, 15% tune, 15% test.
"""
import hashlib

SPLITS = (("train", 0.70), ("tune", 0.85), ("test", 1.00))


def split_of(question_id):
    h = int(hashlib.sha256(question_id.encode("utf-8")).hexdigest()[:8], 16) / 2**32
    return next(name for name, upper in SPLITS if h < upper)
