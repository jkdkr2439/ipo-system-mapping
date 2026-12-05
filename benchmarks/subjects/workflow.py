"""Authored counterexample fixture, not an independently developed subject."""
def produce(value):
    return {'value':value}


def consume(value, ignore=False, fail=False):
    if fail:raise ValueError('intentional fixture failure')
    if ignore:return 0
    return value['value']*2


def unrelated(value):
    return value['value']*2


def retain(value):
    return value
