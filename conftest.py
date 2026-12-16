import os
from hypothesis import settings, Verbosity

settings.register_profile("long", max_examples=1000)
settings.register_profile("fast", max_examples=10)
settings.register_profile("debug", max_examples=10, verbosity=Verbosity.verbose)

