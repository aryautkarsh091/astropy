Fixed a bug in ``separability_matrix`` where nested ``CompoundModel`` instances
were not computing separability correctly. The function now properly handles models
created by combining already-compound models with the ``&`` operator.
