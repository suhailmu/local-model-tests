// Reference: an alarming pair i<j has a[i]-a[j] > j-i, i.e. a[i]+i > a[j]+j.
// So with b[i] = a[i]+i the answer is the number of strict inversions of b,
// counted by merge sort in O(n log n). The count needs 64 bits (up to ~5e11).
#include <cstdint>
#include <cstdio>
#include <vector>

static std::vector<long long> b, tmp;

static std::int32_t sortCount(std::size_t lo, std::size_t hi) {  // [lo, hi)
    if (hi - lo < 2) return 0;
    std::size_t mid = lo + (hi - lo) / 2;
    std::int32_t inv = sortCount(lo, mid) + sortCount(mid, hi);
    std::size_t i = lo, j = mid, k = lo;
    while (i < mid && j < hi) {
        if (b[i] <= b[j]) tmp[k++] = b[i++];          // ties are not inversions
        else { inv += static_cast<std::int32_t>(mid - i); tmp[k++] = b[j++]; }
    }
    while (i < mid) tmp[k++] = b[i++];
    while (j < hi) tmp[k++] = b[j++];
    for (std::size_t t = lo; t < hi; ++t) b[t] = tmp[t];
    return inv;
}

static inline bool readInt(long long& out) {
    int c = getchar_unlocked();
    while (c == ' ' || c == '\n' || c == '\r' || c == '\t') c = getchar_unlocked();
    if (c == EOF) return false;
    bool neg = false;
    if (c == '-') { neg = true; c = getchar_unlocked(); }
    long long v = 0;
    while (c >= '0' && c <= '9') { v = v * 10 + (c - '0'); c = getchar_unlocked(); }
    out = neg ? -v : v;
    return true;
}

int main() {
    long long n;
    if (!readInt(n)) return 0;
    b.resize(n);
    tmp.resize(n);
    for (long long i = 0; i < n; ++i) { long long a; readInt(a); b[i] = a + i; }
    std::printf("%lld\n", static_cast<long long>(sortCount(0, b.size())));
}
