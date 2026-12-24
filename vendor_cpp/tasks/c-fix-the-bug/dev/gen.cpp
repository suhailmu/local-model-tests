// Deterministic day generator for c-fix-the-bug (own splitmix64 PRNG).
// usage: gen <n_transactions> <n_stores> <seed>  > day.in
// Store ids: n_stores distinct ids in [1, 1e9]; amounts uniform in [1, 1e9] cents.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <unordered_set>
#include <vector>

static std::uint64_t state;
static std::uint64_t next() {
    std::uint64_t z = (state += 0x9E3779B97F4A7C15ULL);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}

int main(int argc, char** argv) {
    if (argc != 4) return 2;
    long n = std::atol(argv[1]), k = std::atol(argv[2]);
    state = std::strtoull(argv[3], nullptr, 10);
    std::vector<long> ids;
    std::unordered_set<long> seen;
    while ((long)ids.size() < k) {
        long id = 1 + (long)(next() % 1000000000ULL);
        if (seen.insert(id).second) ids.push_back(id);
    }
    std::printf("%ld\n", n);
    for (long i = 0; i < n; ++i) {
        long id = ids[next() % ids.size()];
        long cents = 1 + (long)(next() % 1000000000ULL);
        std::printf("%ld %ld\n", id, cents);
    }
}
