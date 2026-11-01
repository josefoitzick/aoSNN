// Shim para compilar la fuente Box2D 2.3 de pybox2d sin Python: su b2Settings.h incluye <Python.h> sólo para que
// b2Assert levante PyExc_AssertionError. Aquí una aserción fallida imprime el mensaje y aborta (no se versiona
// pybox2d, por eso no se parchea su fuente).
#pragma once
#include <cstdio>
#include <cstdlib>
inline void b2_shim_assert_fail(const char* msg) { std::fprintf(stderr, "Box2D b2Assert failed: %s\n", msg); std::abort(); }
#define PyExc_AssertionError 0
#define PyErr_SetString(exc, msg) b2_shim_assert_fail(msg)
