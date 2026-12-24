// Naive, correct, O(n^2): checks every pair directly. Must fail the medium/large groups on time.
#include <cstdio>
#include <vector>

int main() {
    long long n;
    if (std::scanf("%lld", &n) != 1) return 0;
    std::vector<long long> a(n);
    for (auto& x : a) std::scanf("%lld", &x);
    long long count = 0;
    for (long long i = 0; i < n; ++i)
        for (long long j = i + 1; j < n; ++j)
            if (a[i] - a[j] > j - i) ++count;
    std::printf("%lld\n", count);
}
