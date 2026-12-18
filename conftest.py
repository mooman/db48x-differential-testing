from hypothesis import settings, Phase, Verbosity

settings.register_profile("db48x", deadline=None)
settings.register_profile("long", parent=settings.get_profile("db48x"), max_examples=1000)
settings.register_profile("fast", parent=settings.get_profile("db48x"), max_examples=10)
settings.register_profile("debug", parent=settings.get_profile("db48x"), max_examples=10, verbosity=Verbosity.verbose)
settings.register_profile("discovery",
    parent=settings.get_profile("db48x"),
    phases=[Phase.generate, Phase.target, Phase.shrink, Phase.explain],
    database=None,
)

settings.load_profile("db48x")
