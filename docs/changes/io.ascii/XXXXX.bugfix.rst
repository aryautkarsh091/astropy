The QDP table reader now accepts commands in any case (lowercase, uppercase, or
mixed case), matching the case-insensitive behavior of the QDP format. Previously,
commands like "READ SERR" had to be uppercase, but now "read serr" or "Read Serr"
are also accepted.
