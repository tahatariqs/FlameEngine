"""What Flame Audio borrows from Flame Engine: errors with a fix, results, and safe file writing."""
from flame.core import ID_RE, Diagnostic, FlameError, Result, digest, file_digest, inside, read_json, write_json, write_text  # noqa: F401

Problem = FlameError
