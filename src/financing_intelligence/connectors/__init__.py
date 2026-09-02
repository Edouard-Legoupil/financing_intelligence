"""Source connector SDK and implementations.

Connectors treat retrieved content as untrusted input (spec 8.6): they never
interpret instructions found in documents, and they are restricted to
allowlisted endpoints configured by administrators.
"""
