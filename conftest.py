from hypothesis import settings, Verbosity

settings.register_profile("db48x", deadline=None)
settings.register_profile("long", parent=settings.get_profile("db48x"), max_examples=1000)
settings.register_profile("fast", parent=settings.get_profile("db48x"), max_examples=10)
settings.register_profile("debug", parent=settings.get_profile("db48x"), max_examples=10, verbosity=Verbosity.verbose)

settings.load_profile("db48x")