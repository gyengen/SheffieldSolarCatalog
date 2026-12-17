# Magnetic field modelling

Does the optional potential-field solver reproduce known mathematical solutions?

## Method

Compare harmonic and uniform inputs with analytical solutions. Check the boundary, divergence, curl, inversion lines and archived outputs.

## Reference and acceptance criteria

Use uniform and harmonic boundary fields, known polarity inversion lines and analytic height profiles. Reconstructed boundary values and layer solutions must meet the tolerances in each test. Archived layers must reopen with the expected shapes and values. CPU cases run without a GPU.

## Limits

These checks address the numerical solver and archive. They do not test whether a measured solar field satisfies the potential-field assumption.

## Run this category

Run from the repository root with `python -m pytest tests/magnetic_modelling -v -ra`.

- [Potential field](test_potential_field.py)

[All objectives](../README.md) · [Test requirements](../../TESTING.md)
