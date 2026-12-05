"""Explicit finite-case output predicates. Source-bound predicates are trusted oracles."""
def equals_expected(observed,expected):
    return observed==expected


def raises_error(observed,expected):
    raise RuntimeError('intentional predicate failure')
