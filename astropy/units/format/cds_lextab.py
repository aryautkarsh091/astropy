# cds_lextab.py. This file automatically created by PLY (version 3.11). Don't edit!
_tabversion   = '3.10'
_lextokens    = set(('CLOSE_BRACKET', 'CLOSE_PAREN', 'DIMENSIONLESS', 'DIVISION', 'OPEN_BRACKET', 'OPEN_PAREN', 'PRODUCT', 'SIGN', 'UFLOAT', 'UINT', 'UNIT', 'X'))
_lexreflags   = 64
_lexliterals  = ''
_lexstateinfo = {'INITIAL': 'inclusive'}
_lexstatere   = {'INITIAL': [('(?P<t_UFLOAT>((\\d+\\.?\\d+)|(\\.\\d+))([eE][+-]?\\d+)?)|(?P<t_SIGN>[+-](?=\\d))|(?P<t_X>[x×])|(?P<t_DIMENSIONLESS>---|-)| (?P<t_UNIT>\\%|°|\\\\h|((?!\\d)\\w)+)|(?P<t_DIVISION>/)|(?P<t_CLOSE_BRACKET>\\])|(?P<t_OPEN_BRACKET>\\[)|(?P<t_CLOSE_PAREN>\\))|(?P<t_OPEN_PAREN>\\()|(?P<t_PRODUCT>\\.)', [None, ('t_UFLOAT', 'UFLOAT'), None, None, None, ('t_SIGN', 'SIGN'), ('t_X', 'X'), ('t_DIMENSIONLESS', 'DIMENSIONLESS'), ('t_UNIT', 'UNIT'), None, (None, 'DIVISION'), (None, 'CLOSE_BRACKET'), (None, 'OPEN_BRACKET'), (None, 'CLOSE_PAREN'), (None, 'OPEN_PAREN'), (None, 'PRODUCT')])]}
_lexstateignore = {'INITIAL': ''}
_lexstateerrorf = {'INITIAL': 't_error'}
_lexstateeoff = {}
