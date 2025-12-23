Fixed ``ascii.qdp`` reader to accept case-insensitive QDP commands (e.g.,
``read serr``, ``Read Serr``, ``READ SERR``). Previously, only uppercase commands
were recognized, causing files with lowercase or mixed-case commands to fail with
``ValueError: Unrecognized QDP line``.
