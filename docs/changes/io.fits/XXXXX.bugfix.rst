``io.fits.Card`` now uses more compact float representations when possible,
preventing unnecessary comment truncation. Float values like ``0.009125`` are
now formatted as ``0.009125`` instead of ``0.009124999999999999``, allowing
for longer comments in FITS headers.
