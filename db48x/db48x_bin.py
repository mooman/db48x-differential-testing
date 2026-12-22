import os
import re
import subprocess

class DB48XBin:
    # These prefixes are just db48x commands to get the output format we can
    # easily compare results
    DEFAULT_PREFIX = """
        ClassicExponent NoTrailingDecimal ImproperFractions BigFractions
        0 MantissaSpacing 0 FractionSpacing NumericalResults
    """.split()

    def __init__(self, cmd=None, prec=None, prefix=DEFAULT_PREFIX):
        self.cmd = cmd or os.environ["DB48X_BIN"]
        self.prefix = prefix

        # Use db48x defaults
        self.prec = prec
        self.sig = None

    def run(self, rpl: str) -> str:
        """Runs db48x command raising error and returning output."""

        parts = [*self.prefix]
        if self.prec is not None:
            parts.append(f"{self.prec} Precision")
        if self.sig is not None:
            parts.append(f"{self.sig} Sig")
        else:
            # if sig is not set, set it to maximum to avoid
            # rouding issuing when comparing results
            parts.append(f"9999 Sig")
        parts.append(rpl)
        combined_run = " ".join(parts)

        res = subprocess.run(
            [str(self.cmd), '-Z', '-H', '-E', combined_run],
            capture_output=True, text=True,
            # Seems to be needed on my NVIDIA machine
            # Headless mode without sound
            env={**os.environ, "LIBVA_DRIVER_NAME": "none"}
        )

        # Raise db48x error as RuntimeError
        err = res.stderr.strip()
        if err:
            # db48x has a common pattern for outputing error
            # we parse for that pattern here.
            pattern = re.compile(r"errors: Error \[(.*?)\]")
            messages = pattern.findall(err)
            if messages:
                raise DB48XError(messages[0])

        # Otherwise, return its results
        return res.stdout.strip()


class DB48XError(Exception):
    """Custom error for db48x runner."""

    def __init__(self, message):
        self.message = message
        super().__init__(self.message)