#include "neat/fast_net.hpp"
#include <algorithm>
#include <cmath>
#include <cstring>
#if defined(__AVX512F__) || (defined(__AVX2__) && defined(__FMA__))
#include <immintrin.h>
#endif

namespace neat {

void FastNet::build(const Network& net) {
    n = static_cast<int>(net.getNeuronCount()); m = std::max(8, (n + 7) / 8 * 8);
    const double dt = net.getTimestep(); h = dt / 2.0;
    const size_t bytes = sizeof(double) * static_cast<size_t>(m) * 11;
    mem.reset(static_cast<double*>(std::aligned_alloc(64, bytes))); std::memset(mem.get(), 0, bytes);
    double** f[11] = {&v, &u, &ge, &gi, &a, &b, &c, &d, &off, &de, &di};          // gi tiene que ir justo después de ge (dest)
    for (int k = 0; k < 11; k++) *f[k] = mem.get() + static_cast<size_t>(k) * m;
    first.assign(n + 1, 0); dest.clear(); w.clear(); list.assign(m, 0); mask.assign(m / 8, 0);
    for (int i = n; i < m; i++) off[i] = -140.0;                                  // relleno: queda quieto en 0 y nunca dispara
    for (int i = 0; i < n; i++) {
        const IzhikevichNeuron& q = net.getNeuron(i);
        a[i] = q.getA(); b[i] = q.getB(); c[i] = q.getC(); d[i] = q.getD(); off[i] = q.getIOffset();
        de[i] = std::exp(-dt / q.getTauExc()); di[i] = std::exp(-dt / q.getTauInh());
        for (int id : net.getOutgoing(i)) {
            const Synapse& s = net.getSynapse(id);
            if (!s.isEnabled()) continue;
            dest.push_back(s.getPostNeuronId() + (s.isExcitatory() ? 0 : m)); w.push_back(s.getWeight());
        }
        first[i + 1] = static_cast<int>(dest.size());
    }
    reset();
}

void FastNet::reset() {
    for (int i = 0; i < m; i++) { v[i] = c[i]; u[i] = b[i] * v[i]; ge[i] = 0.0; gi[i] = 0.0; }
    std::fill(mask.begin(), mask.end(), 0); fired = 0; since_flush = 0;
}

int FastNet::step() {
    for (int k = 0; k < fired; k++) {
        const int i = list[k];
        for (int j = first[i], e = first[i + 1]; j < e; j++) ge[dest[j]] += w[j];
    }
    // Una conductancia sin entradas decae hasta números desnormalizados, que son lentos. Antes de llegar ahí se pone en 0: menos de 1e-250 mA no
    // cambia ningún potencial (se suma a 140 mV).
    if (++since_flush == 64) { since_flush = 0; for (int i = 0; i < 2 * m; i++) ge[i] = ge[i] < 1e-250 ? 0.0 : ge[i]; }

    // Las mismas cuentas y en el mismo orden que IzhikevichNeuron::step(), con las multiplicaciones y sumas fundidas (FMA) donde las funde g++:
    // dos medios pasos de Euler, con los límites de seguridad de v y u, y el reinicio al disparar.
    constexpr double VMAX = 1.0e4, UMAX = 1.0e6, TH = 30.0;
    fired = 0;
#if defined(__AVX512F__)
    const __m512d H = _mm512_set1_pd(h), k04 = _mm512_set1_pd(0.04), k5 = _mm512_set1_pd(5.0), k140 = _mm512_set1_pd(140.0), th = _mm512_set1_pd(TH);
    const __m512d vhi = _mm512_set1_pd(VMAX), vlo = _mm512_set1_pd(-VMAX), uhi = _mm512_set1_pd(UMAX), ulo = _mm512_set1_pd(-UMAX);
    for (int i = 0; i < n; i += 8) {
        const __m512d x = _mm512_mul_pd(_mm512_load_pd(ge + i), _mm512_load_pd(de + i)), y = _mm512_mul_pd(_mm512_load_pd(gi + i), _mm512_load_pd(di + i));
        _mm512_store_pd(ge + i, x); _mm512_store_pd(gi + i, y);
        const __m512d I = _mm512_add_pd(_mm512_sub_pd(x, y), _mm512_load_pd(off + i)), A = _mm512_load_pd(a + i), B = _mm512_load_pd(b + i);
        __m512d V = _mm512_load_pd(v + i), U = _mm512_load_pd(u + i);
        for (int s = 0; s < 2; s++) {
            const __m512d q = _mm512_fmadd_pd(_mm512_mul_pd(k04, V), V, _mm512_mul_pd(k5, V));
            V = _mm512_fmadd_pd(_mm512_add_pd(_mm512_sub_pd(_mm512_add_pd(q, k140), U), I), H, V);
            V = _mm512_min_pd(vhi, _mm512_max_pd(vlo, V));
            U = _mm512_fmadd_pd(_mm512_mul_pd(A, _mm512_fmsub_pd(B, V, U)), H, U);
            U = _mm512_min_pd(uhi, _mm512_max_pd(ulo, U));
        }
        const __mmask8 f = _mm512_cmp_pd_mask(V, th, _CMP_GE_OQ);
        _mm512_store_pd(v + i, _mm512_mask_load_pd(V, f, c + i)); _mm512_store_pd(u + i, _mm512_mask_add_pd(U, f, U, _mm512_load_pd(d + i)));
        mask[i >> 3] = static_cast<uint8_t>(f);
        for (unsigned z = f; z; z &= z - 1) list[fired++] = i + __builtin_ctz(z);
    }
#elif defined(__AVX2__) && defined(__FMA__)
    const __m256d H = _mm256_set1_pd(h), k04 = _mm256_set1_pd(0.04), k5 = _mm256_set1_pd(5.0), k140 = _mm256_set1_pd(140.0), th = _mm256_set1_pd(TH);
    const __m256d vhi = _mm256_set1_pd(VMAX), vlo = _mm256_set1_pd(-VMAX), uhi = _mm256_set1_pd(UMAX), ulo = _mm256_set1_pd(-UMAX);
    for (int i = 0; i < n; i += 8) {
        unsigned f = 0;
        for (int k = i; k < i + 8; k += 4) {
            const __m256d x = _mm256_mul_pd(_mm256_load_pd(ge + k), _mm256_load_pd(de + k)), y = _mm256_mul_pd(_mm256_load_pd(gi + k), _mm256_load_pd(di + k));
            _mm256_store_pd(ge + k, x); _mm256_store_pd(gi + k, y);
            const __m256d I = _mm256_add_pd(_mm256_sub_pd(x, y), _mm256_load_pd(off + k)), A = _mm256_load_pd(a + k), B = _mm256_load_pd(b + k);
            __m256d V = _mm256_load_pd(v + k), U = _mm256_load_pd(u + k);
            for (int s = 0; s < 2; s++) {
                const __m256d q = _mm256_fmadd_pd(_mm256_mul_pd(k04, V), V, _mm256_mul_pd(k5, V));
                V = _mm256_fmadd_pd(_mm256_add_pd(_mm256_sub_pd(_mm256_add_pd(q, k140), U), I), H, V);
                V = _mm256_min_pd(vhi, _mm256_max_pd(vlo, V));
                U = _mm256_fmadd_pd(_mm256_mul_pd(A, _mm256_fmsub_pd(B, V, U)), H, U);
                U = _mm256_min_pd(uhi, _mm256_max_pd(ulo, U));
            }
            const __m256d g = _mm256_cmp_pd(V, th, _CMP_GE_OQ);
            _mm256_store_pd(v + k, _mm256_blendv_pd(V, _mm256_load_pd(c + k), g)); _mm256_store_pd(u + k, _mm256_blendv_pd(U, _mm256_add_pd(U, _mm256_load_pd(d + k)), g));
            f |= static_cast<unsigned>(_mm256_movemask_pd(g)) << (k - i);
        }
        mask[i >> 3] = static_cast<uint8_t>(f);
        for (unsigned z = f; z; z &= z - 1) list[fired++] = i + __builtin_ctz(z);
    }
#else
    std::fill(mask.begin(), mask.end(), 0);
    for (int i = 0; i < n; i++) {
        ge[i] *= de[i]; gi[i] *= di[i];
        for (int s = 0; s < 2; s++) {
            const double I = ge[i] - gi[i] + off[i];
            const double dv = (0.04 * v[i] * v[i] + 5.0 * v[i] + 140.0 - u[i] + I) * h; v[i] += dv; v[i] = std::clamp(v[i], -VMAX, VMAX);
            const double du = a[i] * (b[i] * v[i] - u[i]) * h; u[i] += du; u[i] = std::clamp(u[i], -UMAX, UMAX);
        }
        if (v[i] >= TH) { v[i] = c[i]; u[i] += d[i]; mask[i >> 3] |= static_cast<uint8_t>(1u << (i & 7)); list[fired++] = i; }
    }
#endif
    return fired;
}

} // namespace neat
